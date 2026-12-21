"""Run with python -m data_governance.gateway."""

import argparse
import asyncio
from collections import deque
from datetime import datetime, timezone
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import sys
from time import monotonic
from uuid import RFC_4122, UUID, uuid4

from .provider import (
    CONTRACT_KIND, EXECUTION_KIND, INSTRUCTION_KIND,
    JEV_FOCUS, JEV_SUFFICIENCY, JEV_TEMPLATES, JEV_URL, PLAN_FIXTURES,
    JevProvider, MockProvider, encode_review_bytes, p2_policy_auto_allowed,
    p3_policy_auto_allowed, parse_review_payload, read_jev_key, review_extra_focus,
)

TOOL = "review_demo"
TOOL_PLAN = "review_plan"
TOOL_EXECUTION = "review_execution"
TOOL_INSTRUCTION = "review_instruction"
SERVER_NAME = "data-governance"
KIND_BY_TOOL = {
    TOOL_PLAN: CONTRACT_KIND,
    TOOL_EXECUTION: EXECUTION_KIND,
    TOOL_INSTRUCTION: INSTRUCTION_KIND,
}
TOOLS = (TOOL, TOOL_PLAN, TOOL_EXECUTION, TOOL_INSTRUCTION)
DESTINATION = "mock-local"
POLICY_VERSION = 1
TEMPLATES = {
    "synthetic_baseline": b'{"scenario":"synthetic_baseline"}',
    "synthetic_edge": b'{"scenario":"synthetic_edge"}',
}
for _name, (_requirement, _plan) in PLAN_FIXTURES.items():
    TEMPLATES[_name] = json.dumps(
        {"requirement": _requirement, "plan": _plan},
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
AUTO_APPROVE_SCENARIOS = frozenset(PLAN_FIXTURES)
DEMO_SCHEMA = {
    "type": "object",
    "properties": {
        "scenario": {"type": "string", "enum": list(TEMPLATES)},
    },
    "additionalProperties": False,
}
CONTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "contract": {"type": "object"},
        "request_id": {"type": "string"},
        "confirmation": {"type": "string"},
    },
    "additionalProperties": False,
}
SCHEMA = DEMO_SCHEMA
DECISIONS = {"review_again", "no_objection"}
AUDIT_LIMIT = 1024 * 1024
CHECKOUT = Path(__file__).resolve().parents[1]


def approval_binding(request_id, nonce, payload, destination=DESTINATION):
    return {
        "request_id": request_id,
        "nonce": nonce,
        "sha256": sha256(payload).hexdigest(),
        "destination": destination,
        "policy_version": POLICY_VERSION,
    }


def read_json(path):
    with path.open("rb") as file:
        raw = file.read(32769)
    if len(raw) > 32768:
        raise ValueError("approval record too large")
    return json.loads(raw, object_pairs_hook=unique_object)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def publish_json(path, data):
    temporary = path.with_suffix(f".{uuid4()}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=True)
        # Both files are in the same directory.
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def approval_cli(state, request_id, *, destination=DESTINATION, templates=TEMPLATES):
    try:
        identifier = UUID(request_id)
        if str(identifier) != request_id or identifier.variant != RFC_4122 or identifier.version != 4:
            return False
        request = read_json(state / f"{request_id}.request.json")
        payload = request.pop("payload").encode("ascii")
        expected = approval_binding(request_id, request["nonce"], payload, destination)
        if request != expected:
            return False
        if payload not in templates.values():
            parse_review_payload(payload)
        print(json.dumps({**expected, "payload": payload.decode("ascii")}, indent=2))
        if input("Type APPROVE to send these bytes: ") != "APPROVE":
            return False
        publish_json(state / f"{request_id}.approval.json", expected)
        return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError, RecursionError):
        return False


class Gateway:
    def __init__(self, state, *, provider=None, clock=monotonic, destination=DESTINATION,
                 templates=None, audit_provider=None, approval_mode="manual"):
        self.state = state.resolve()
        if self.state.is_relative_to(CHECKOUT):
            raise ValueError("Runtime state must be outside the Git checkout")
        self.state.mkdir(parents=True, exist_ok=True)
        self.provider = MockProvider() if provider is None else provider
        self.destination = destination
        self.templates = TEMPLATES if templates is None else templates
        self.audit_provider = DESTINATION if audit_provider is None else audit_provider
        if approval_mode not in {"manual", "synthetic-auto"}:
            raise ValueError("invalid approval mode")
        self.approval_mode = approval_mode
        self.auto_payloads = {
            self.templates[name] for name in AUTO_APPROVE_SCENARIOS if name in self.templates
        }
        self.clock = clock
        self.approval_timeout = 120
        self.provider_timeout = 5
        self.busy = False
        self.calls = 0
        self.recent_calls = deque()
        self.pending_audit = None
        self.approval_kind = "manual"
        self.advisory = {}
        self.prompt = {}
        self.audit_path = self.state / "audit.jsonl"

    def audit(self, request_id, event, outcome, attempt):
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "event": event,
            "outcome": outcome,
            "provider": self.audit_provider,
            "attempt": attempt,
            "approval": self.approval_kind,
        }
        line = (json.dumps(record, separators=(",", ":")) + "\n").encode("ascii")
        reserve = 256 if event == "dispatch" else 0
        with self.audit_path.open("ab", buffering=0) as file:
            if file.tell() + len(line) + reserve > AUDIT_LIMIT:
                raise OSError("audit capacity")
            position = file.tell()
            try:
                if file.write(line) != len(line):
                    raise OSError("short audit write")
                os.fsync(file.fileno())
            except OSError:
                file.truncate(position)
                raise

    def recover_audit(self):
        try:
            with self.audit_path.open("rb") as file:
                previous = file.read(AUDIT_LIMIT + 1)
        except FileNotFoundError:
            return
        if not previous:
            return
        if len(previous) > AUDIT_LIMIT or not previous.endswith(b"\n"):
            raise ValueError("incomplete audit")
        last = json.loads(previous.splitlines()[-1])
        event = last["event"]
        if event == "dispatch":
            request_id = str(UUID(last["request_id"]))
            self.pending_audit = (request_id, "result", "interrupted", 1)
        elif event != "result":
            raise ValueError("invalid audit event")

    async def approve(self, binding, payload):
        templated = payload in self.templates.values()
        if not templated:
            try:
                parse_review_payload(payload)
            except (ValueError, TypeError, KeyError, RecursionError):
                return False
        elif self.approval_mode == "synthetic-auto" and payload in self.auto_payloads:
            self.approval_kind = "policy"
            return True
        self.approval_kind = "manual"
        request_id = binding["request_id"]
        request = self.state / f"{request_id}.request.json"
        approval = self.state / f"{request_id}.approval.json"
        deadline = self.clock() + self.approval_timeout
        try:
            publish_json(request, {**binding, "payload": payload.decode("ascii")})
            while self.clock() < deadline:
                try:
                    granted = read_json(approval)
                except FileNotFoundError:
                    await asyncio.sleep(0.05)
                    continue
                return (
                    json.dumps(granted, sort_keys=True) == json.dumps(binding, sort_keys=True)
                    and self.clock() < deadline
                )
            return False
        finally:
            request.unlink(missing_ok=True)
            approval.unlink(missing_ok=True)

    def quota_available(self):
        now = self.clock()
        while self.recent_calls and now - self.recent_calls[0] >= 60:
            self.recent_calls.popleft()
        return self.calls < 10 and len(self.recent_calls) < 5

    async def call(self, name, arguments):
        if name not in TOOLS:
            return "denied", None
        self.advisory = {}
        self.prompt = {}
        if type(arguments) is not dict:
            return "invalid_input", None
        keys = arguments.keys()
        if name == TOOL:
            if keys != {"scenario"}:
                return "invalid_input", None
            scenario = arguments["scenario"]
            if type(scenario) is not str or scenario not in self.templates:
                return "invalid_input", None
            payload = self.templates[scenario]
        elif keys == {"contract"}:
            try:
                payload = encode_review_bytes(arguments["contract"])
                kind = parse_review_payload(payload)["kind"]
            except (ValueError, TypeError, KeyError, RecursionError):
                return "invalid_input", None
            if kind != KIND_BY_TOOL[name]:
                return "denied", None
            auto_policy = (
                self.approval_mode == "synthetic-auto"
                and (
                    p2_policy_auto_allowed(payload)
                    or p3_policy_auto_allowed(payload)
                )
            )
            if not auto_policy:
                if self.busy:
                    return "busy", None
                self.busy = True
                try:
                    return self.queue_contract(payload, name)
                finally:
                    self.busy = False
        elif keys == {"request_id", "confirmation"}:
            payload, error = self.take_confirmed_contract(
                arguments["request_id"], arguments["confirmation"], name,
            )
            if error is not None:
                return error, None
            if payload is None:
                return "invalid_input", None
        else:
            return "invalid_input", None
        if self.busy:
            return "busy", None
        self.busy = True
        try:
            auto_policy = (
                keys == {"contract"}
                and self.approval_mode == "synthetic-auto"
                and (
                    p2_policy_auto_allowed(payload)
                    or p3_policy_auto_allowed(payload)
                )
            )
            return await self.review(
                payload,
                preapproved=keys == {"request_id", "confirmation"} or auto_policy,
                policy=auto_policy,
            )
        finally:
            self.busy = False

    def queue_contract(self, payload, tool):
        request_id = str(uuid4())
        nonce = uuid4().hex
        binding = approval_binding(request_id, nonce, payload, self.destination)
        record = {
            **binding,
            "payload": payload.decode("ascii"),
            "queued_at": self.clock(),
            "tool": tool,
        }
        try:
            publish_json(self.state / f"{request_id}.request.json", record)
        except OSError:
            return "audit_unavailable", None
        self.approval_kind = "manual"
        self.prompt = {
            "request_id": request_id,
            "sha256": binding["sha256"],
            "payload": record["payload"],
        }
        return "approval_required", None

    def take_confirmed_contract(self, request_id, confirmation, tool):
        if confirmation != "APPROVE" or type(request_id) is not str:
            return None, None
        try:
            identifier = UUID(request_id)
            if str(identifier) != request_id or identifier.variant != RFC_4122 or identifier.version != 4:
                return None, None
            path = self.state / f"{request_id}.request.json"
            record = read_json(path)
            payload = record.pop("payload").encode("ascii")
            queued_at = record.pop("queued_at")
            queued_tool = record.pop("tool")
            expected = approval_binding(request_id, record["nonce"], payload, self.destination)
            if record != expected:
                return None, None
            if queued_tool != tool:
                return None, "denied"
            if type(queued_at) not in (int, float) or isinstance(queued_at, bool):
                return None, None
            if self.clock() - float(queued_at) > self.approval_timeout:
                path.unlink(missing_ok=True)
                return None, None
            canonical = parse_review_payload(payload)
            if canonical.get("kind") != KIND_BY_TOOL[tool]:
                return None, "denied"
            path.unlink(missing_ok=True)
            return payload, None
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return None, None

    async def review(self, payload, *, preapproved=False, policy=False):
        try:
            if self.pending_audit is not None:
                self.audit(*self.pending_audit)
                self.pending_audit = None
        except OSError:
            return "audit_unavailable", None
        if not self.quota_available():
            return "quota_exhausted", None

        request_id = str(uuid4())
        nonce = uuid4().hex
        binding = approval_binding(request_id, nonce, payload, self.destination)
        try:
            if preapproved:
                self.approval_kind = "policy" if policy else "manual"
            elif not await self.approve(binding, payload):
                return "approval_required", None
            if binding != approval_binding(request_id, nonce, payload, self.destination):
                return "approval_required", None
        except (OSError, ValueError, RecursionError):
            return "approval_required", None

        try:
            self.audit(request_id, "dispatch", "approved", 1)
        except OSError:
            return "audit_unavailable", None
        self.calls += 1
        self.recent_calls.append(self.clock())
        outcome, decision = "provider_unavailable", None
        try:
            async with asyncio.timeout(self.provider_timeout):
                response = await self.provider.review(payload)
            extra_focus = ()
            contract = False
            try:
                extra_focus = review_extra_focus(parse_review_payload(payload))
                contract = True
            except (ValueError, TypeError, KeyError, RecursionError):
                pass
            labels = validate_response(response, extra_focus=extra_focus)
            if labels is None:
                decision = None
            elif contract and set(labels) != {"decision", "sufficiency", "focus"}:
                decision = None
            elif not contract and set(labels) != {"decision"}:
                decision = None
            else:
                decision = labels["decision"]
                self.advisory = labels
            outcome = "ok" if decision is not None else "invalid_response"
        except TimeoutError:
            outcome = "provider_timeout"
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        except Exception:
            pass
        finally:
            self.pending_audit = (request_id, "result", outcome, 1)
            try:
                self.audit(*self.pending_audit)
                self.pending_audit = None
            except OSError:
                pass
        if self.pending_audit is not None:
            return "audit_unavailable", None
        return outcome, decision


def validate_response(response, extra_focus=()):
    if type(response) is not bytes or len(response) > 1024:
        return None
    try:
        data = json.loads(response, object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        return None
    if type(data) is not dict:
        return None
    decision = data.get("decision")
    if type(decision) is not str or decision not in DECISIONS:
        return None
    if set(data) == {"decision"}:
        return data
    if set(data) == {"decision", "sufficiency", "focus"}:
        if data["sufficiency"] not in JEV_SUFFICIENCY:
            return None
        if data["focus"] not in JEV_FOCUS and data["focus"] not in extra_focus:
            return None
        if type(data["sufficiency"]) is not str or type(data["focus"]) is not str:
            return None
        return data
    return None


async def serve(gateway):
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    server = Server(SERVER_NAME)

    @server.list_tools()
    async def list_tools():
        return [
            types.Tool(
                name=TOOL,
                description="Review a synthetic A1 scenario",
                inputSchema=DEMO_SCHEMA,
            ),
            types.Tool(
                name=TOOL_PLAN,
                description="Review a minimized plan contract",
                inputSchema=CONTRACT_SCHEMA,
            ),
            types.Tool(
                name=TOOL_EXECUTION,
                description="Review a minimized execution contract",
                inputSchema=CONTRACT_SCHEMA,
            ),
            types.Tool(
                name=TOOL_INSTRUCTION,
                description="Review a minimized instruction contract",
                inputSchema=CONTRACT_SCHEMA,
            ),
        ]

    async def call_tool(request):
        # Register directly to validate original tool arguments and own error messages.
        outcome, decision = await gateway.call(request.params.name, request.params.arguments)
        body = {"status": outcome}
        if decision is not None:
            body["decision"] = decision
        for key in ("sufficiency", "focus"):
            value = gateway.advisory.get(key)
            if value is not None:
                body[key] = value
        if outcome == "approval_required":
            body.update(gateway.prompt)
        return types.ServerResult(types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(body))],
            isError=outcome not in {"ok", "approval_required"},
        ))

    server.request_handlers[types.CallToolRequest] = call_tool
    async with stdio_server(stdin=validated_stdin()) as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


async def validated_stdin():
    # The SDK JSON decoder accepts duplicate keys and keeps only the last value.
    while raw := await asyncio.to_thread(sys.stdin.buffer.readline):
        line = raw.decode("utf-8", errors="replace")
        try:
            json.loads(line, object_pairs_hook=unique_object)
        except (ValueError, RecursionError):
            try:
                frame = json.loads(line)
            except (ValueError, RecursionError):
                continue
            if isinstance(frame, dict) and frame.get("method") == "tools/call":
                # Preserve correlation while routing the call to the fixed error.
                raw_name = frame.get("params", {}).get("name") if isinstance(frame.get("params"), dict) else None
                frame = {
                    "jsonrpc": "2.0", "id": frame.get("id"), "method": "tools/call",
                    "params": {
                        "name": raw_name if raw_name in TOOLS else TOOL,
                        "arguments": {},
                    },
                }
                yield json.dumps(frame)
            continue
        yield line


def run_server(gateway):
    # Hold a Windows file lock for the lifetime of the sole writer.
    import msvcrt

    with (gateway.state / "server.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        gateway.recover_audit()
        asyncio.run(serve(gateway))


def select_policy(name):
    if name == "mock":
        return DESTINATION, TEMPLATES, DESTINATION
    return JEV_URL, JEV_TEMPLATES, "jev"


def main():
    default_state = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PersonalAIGovernance" / "gateway"
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-dir", type=Path, default=default_state)
    parser.add_argument("--provider", choices=("mock", "jev"), default="mock")
    parser.add_argument("--approval-mode", choices=("manual", "synthetic-auto"), default="manual")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve")
    commands.add_parser("approve").add_argument("request_id")
    args = parser.parse_args()
    destination, templates, audit_provider = select_policy(args.provider)
    if args.command == "approve":
        state = args.state_dir.resolve()
        granted = approval_cli(state, args.request_id, destination=destination, templates=templates)
        if state.is_relative_to(CHECKOUT) or not granted:
            print("Approval not granted")
            return 1
        return 0
    provider = MockProvider() if args.provider == "mock" else JevProvider(read_jev_key())
    # SDK parse/validation diagnostics can include original protocol input.
    logging.disable(logging.CRITICAL)
    try:
        run_server(Gateway(
            args.state_dir, provider=provider, destination=destination,
            templates=templates, audit_provider=audit_provider,
            approval_mode=args.approval_mode,
        ))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
