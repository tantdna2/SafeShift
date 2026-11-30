"""Submit the single Owner-approved PR #216 smoke through the D-drive Operator."""
from argparse import ArgumentParser
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess

from safeshift.candidates.source import require
from safeshift.data.saved_reports import json_bytes, sha256, strict_json
from safeshift.evaluation.full_train_benchmark import is_sha256
from safeshift.fulltrain.ct1_run import REVISION
from safeshift.fulltrain import ct1_smoke
from safeshift.fulltrain.qwen_semantics import fields
from safeshift.internvl3763_operator import api
from safeshift.kaggle_handoff import lock
from safeshift.pilot.artifacts import safe, write, write_bytes
from scripts.build_ct1_kaggle_notebooks import ROOT, content, owner_settings
from scripts.prepare_ct1_native_pilot import source_payload
from scripts.submit_internvl_v2 import bounded_http

PROJECT = Path("D:/SafeShift")
LEDGER = "data/processed/ct1-native-operator/pr216-smoke"
JOB = "safeshift-ct1-smoke-pr216"
LIMITS = {"jobs": 1, "images": 1, "calls": 3, "physical_gpus": 2, "seconds": 5400}
ROLES = ("source", "pilot_input", "checkpoint", "software_input")
DIRECT_ROLES = (*ROLES, "runtime_input")
AGENT_ROUTE = "PR216_AGENT_DIRECT_SMOKE_V1"
PLAN_SHA = "a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5"
SOFTWARE_SHA = "f5af28b0d7b77b30a88732d2416b9216435bd1328e7d1aa336b753d3817820cc"


def prepare(request):
    required = {"settings", "inputs", "kaggle_owner", "data_authority_ref"}
    ui = "owner_ui_slug" in request
    direct = "agent_attempt" in request
    fields(request, required | ({"owner_ui_slug"} if ui else set()) | ({"agent_attempt"} if direct else set()))
    require(not (ui and direct), "CT1_OWNER_UI_SMOKE_REQUIRES_OWNER")
    slug_for_ui = request.get("owner_ui_slug")
    inputs = request["inputs"]
    roles = DIRECT_ROLES if direct else ROLES
    fields(inputs, set(roles))
    account = request["kaggle_owner"]
    require(type(account) is str and re.fullmatch(r"[a-z0-9_-]{1,64}", account), "CT1_KAGGLE_ACCOUNT")
    authority = request["data_authority_ref"]
    require(type(authority) is str and 0 < len(authority.strip()) <= 512, "CT1_INPUT_RIGHTS_EVIDENCE")
    settings = request["settings"]
    owner_settings(settings)
    owner = settings["owner"]
    if direct:
        attempt = request["agent_attempt"]
        fields(attempt, {"route", "attempt_id", "prior_attempts"})
        require(attempt["route"] == AGENT_ROUTE and ct1_smoke.selected(owner), "CT1_AGENT_DIRECT_ROUTE")
        require(type(attempt["attempt_id"]) is str and re.fullmatch(r"[0-9a-f]{12}", attempt["attempt_id"])
                and owner["run_id"] == "ct1-smoke-" + attempt["attempt_id"], "CT1_AGENT_ATTEMPT_ID")
        history = attempt["prior_attempts"]
        require(type(history) is list and len(history) <= 64, "CT1_BOUNDED_PRIOR_ATTEMPTS")
        keys = set()
        for row in history:
            fields(row, {"job", "version", "status", "code_sha256", "collection_receipt", "collection_sha256"})
            require(type(row["job"]) is str and re.fullmatch(re.escape(account) + r"/[a-z0-9-]+", row["job"])
                    and type(row["version"]) is int and 0 < row["version"] <= 64
                    and row["status"] in ("COMPLETE", "ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED")
                    and is_sha256(row["code_sha256"]) and is_sha256(row["collection_sha256"]),
                    "CT1_TERMINAL_COLLECTION_HISTORY")
            require((row["job"], row["version"]) not in keys, "CT1_DUPLICATE_PRIOR_ATTEMPT")
            keys.add((row["job"], row["version"]))
        for job in {r["job"] for r in history}:
            versions = {r["version"] for r in history if r["job"] == job}
            require(versions == set(range(1, max(versions)+1)), "CT1_NONCONTIGUOUS_PRIOR_VERSIONS")
    else:
        require("loader_route" not in owner, "CT1_AGENT_DIRECT_REQUEST_REQUIRED")
    require(owner["plan_sha256"] == PLAN_SHA and owner["software_marker_sha256"] == SOFTWARE_SHA,
            "CT1_EXACT_PILOT_PLAN_AND_SOFTWARE")
    mounts = {role: owner[role] for role in roles if role != "source"}
    mounts["source"] = settings["source"]
    for role, ref in inputs.items():
        require(type(ref) is str and re.fullmatch(account + r"/[a-z0-9-]+/[1-9][0-9]*", ref),
                "CT1_OWNER_PRIVATE_VERSIONED_INPUT_REF")
        slug = ref.split("/")[1]
        match = re.fullmatch(r"/kaggle/input/(?:datasets/" + re.escape(account) + "/)?"
                             + re.escape(slug) + r"(?:/[a-zA-Z0-9._-]+)*", mounts[role])
        require(match and all(part not in (".", "..") and part.casefold() != "test"
                              for part in mounts[role].split("/")), "CT1_MOUNT_INPUT_BINDING")
    require(len({ref.rsplit("/", 1)[0] for ref in inputs.values()}) == len(roles)
            and owner["checkpoint"].endswith("/" + REVISION), "CT1_FOUR_DISTINCT_INPUTS")
    if direct:
        require(inputs["runtime_input"] == account + "/ct1-qwen-cpu-runtime/1",
                "CT1_EXISTING_PREBUILT_RUNTIME_V1")
        require(all(inputs[role] == account + "/" + slug + "/1" for role, slug in (
            ("pilot_input", "ct1-train48"), ("checkpoint", "ct1-qwen-checkpoint"),
            ("software_input", "ct1-qwen-software"))), "CT1_EXISTING_SEALED_INPUTS_ONLY")
    if ui:
        require(type(slug_for_ui) is str and re.fullmatch(re.escape(JOB) + r"-[a-z0-9-]{1,30}", slug_for_ui),
                "CT1_OWNER_UI_SMOKE_SLUG")
    slug = JOB + "-" + request["agent_attempt"]["attempt_id"] if direct else (slug_for_ui or JOB)
    bound = {**request, "job": account + "/" + slug,
             "version": 2 if ui else 1, "limits": LIMITS,
             "authority": AGENT_ROUTE if direct else "PR216_OWNER_APPROVED_OPERATOR_SMOKE_ONLY"}
    if direct:
        bound["engineering"] = {"loader_route": ct1_smoke.ROUTE, "ram_admission_scope": ct1_smoke.SCOPE,
                                "r5_total_seconds": 30, "actual_ram_floor_bytes": ct1_smoke.FLOOR,
                                "reader_phase_seconds": ct1_smoke.PHASE_SECONDS, "setup_seconds": 600}
    seal = sha256(json_bytes(bound))
    if direct:
        # OWNER is rendered as a Python literal. Canonical key order must
        # survive saving/reloading the exact same JSON request.
        owner = strict_json(json_bytes(owner))
    notebook = content("smoke", {**settings, "owner": {**owner, "operator_request_sha256": seal}})
    if direct:
        canonical = strict_json(notebook)
        for cell in canonical["cells"]:
            cell["source"] = "".join(cell["source"])
        notebook = json_bytes(canonical)
    return bound, seal, notebook


def provider_inventory(client, request):
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetRequest

    account = request["kaggle_owner"]
    require(client.get_config_value(client.CONFIG_NAME_USER) == account, "CT1_KAGGLE_ACCOUNT_MISMATCH")
    owned, tokens, token = set(), set(), None
    for page in range(1, 17):
        reply = client.kernels_list_with_response(mine=True, page_size=100, page_token=token,
                                                  page=None if token else page)
        refs = [row.ref for row in reply.kernels]
        require(len(set(refs)) == len(refs) and not owned.intersection(refs)
                and all(ref.startswith(account + "/") for ref in refs), "CT1_INCOMPLETE_PROVIDER_HISTORY")
        owned.update(refs)
        token = reply.next_page_token
        if not token and len(refs) < 100:
            break
        require(not token or token not in tokens, "CT1_INCOMPLETE_PROVIDER_HISTORY")
        if token:
            tokens.add(token)
    else:
        raise ValueError("CT1_INCOMPLETE_PROVIDER_HISTORY")
    if request.get("authority") == AGENT_ROUTE:
        verify_prior_attempts(client, request, owned)
    else:
        require(not any("ct1-smoke-" in ref for ref in owned), "CT1_PRIOR_SMOKE_DO_NOT_SUBMIT")
    with client.build_kaggle_client() as remote:
        for ref in request["inputs"].values():
            owner, slug, version = ref.split("/")
            query = ApiGetDatasetRequest()
            query.owner_slug, query.dataset_slug = owner, slug
            data = remote.datasets.dataset_api_client.get_dataset(query)
            require(data.ref == f"{owner}/{slug}" and data.is_private is True
                    and data.current_version_number == int(version), "CT1_PRIVATE_INPUT_VERSION_UNVERIFIED")
            files = client.dataset_list_files(ref, page_size=1)
            require(files.files and not files.error_message, "CT1_PRIVATE_INPUT_FILES_UNKNOWN")
    return {"owned_jobs_sha256": sha256(json_bytes(sorted(owned))), "inputs": request["inputs"],
            "gpu_quota_wire": read_quota(client)}


def verify_prior_attempts(client, request, owned):
    """Read-only authentication of terminal code and locally sealed collection."""
    history = request["agent_attempt"]["prior_attempts"]
    known = {row["job"] for row in history}
    for job in known:
        versions = {r["version"] for r in history if r["job"] == job}
        require(all(type(v) is int and 0 < v <= 64 for v in versions)
                and versions == set(range(1, max(versions)+1)), "CT1_NONCONTIGUOUS_PRIOR_VERSIONS")
    prior = {ref for ref in owned if "ct1-smoke-" in ref}
    require(request["job"] not in owned and prior == known, "CT1_UNKNOWN_PRIOR_SMOKE_NO_SUBMIT")
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    from safeshift.internvl3763_operator import kernel_version_label, code_hash

    for job in sorted(known):
        # Ask for latest separately. A version-labelled source response alone
        # cannot prove nobody created another version after its collection.
        query = ApiGetKernelRequest()
        query.user_name, query.kernel_slug = job.split("/")
        with client.build_kaggle_client() as remote:
            latest = remote.kernels.kernels_api_client.get_kernel(query).metadata
        require(latest is not None and latest.ref == job and latest.is_private is True
                and latest.current_version_number == max(r["version"] for r in history if r["job"] == job),
                "CT1_PRIOR_CODE_IDENTITY_DRIFT")
    for row in history:
        # Collection is a root-Operator custody receipt, never provider authority.
        relative = row["collection_receipt"]
        require(type(relative) is str and relative.startswith("data/processed/"), "CT1_LOCAL_COLLECTION_PATH")
        path = safe(PROJECT, relative)
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536
                and path.stat().st_nlink == 1, "CT1_COLLECTION_RECEIPT_REQUIRED")
        raw = path.read_bytes()
        receipt = strict_json(raw)
        require(sha256(raw) == row["collection_sha256"]
                and all(receipt.get(k) == row[k] for k in ("job", "version", "status"))
                and receipt.get("reconciled") is True, "CT1_COLLECTION_NOT_RECONCILED")
        ref = row["job"] + "/" + str(row["version"])
        require(str(client.kernels_status(ref).status).split(".")[-1] == row["status"],
                "CT1_PRIOR_JOB_RUNNING_OR_UNKNOWN")
        query = ApiGetKernelRequest()
        query.user_name, query.kernel_slug = row["job"].split("/")
        query.version_label = kernel_version_label(row["version"])
        with client.build_kaggle_client() as remote:
            value = remote.kernels.kernels_api_client.get_kernel(query)
        require(value.metadata is not None and value.metadata.ref == row["job"]
                and value.metadata.is_private is True
                and value.metadata.current_version_number == row["version"]
                and len(value.blob.source.encode("utf-8")) <= 2**20
                and code_hash(strict_json(value.blob.source.encode("utf-8"))) == row["code_sha256"],
                "CT1_PRIOR_CODE_IDENTITY_DRIFT")


class QuotaResponse:
    @staticmethod
    def prepare_from(response):
        # The SDK duration deserializer truncates nanoseconds to microseconds.
        require(len(response.content) <= 65536, "CT1_GPU_QUOTA_RESPONSE_BOUND")
        return verify_quota(strict_json(response.content)["gpuQuota"])


def read_quota(client):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetAcceleratorQuotaStatisticsRequest

    with client.build_kaggle_client() as remote:
        return remote.http_client().call("kernels.KernelsApiService", "GetAcceleratorQuotaStatistics",
                                         ApiGetAcceleratorQuotaStatisticsRequest(), QuotaResponse)


def verify_quota(gpu):
    wire = {name: gpu.get(field) for name, field in (
        ("used", "timeUsed"), ("reserved", "timeReserved"), ("total", "totalTimeAllowed"))}
    require(all(type(text) is str and re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,9})?s", text)
                for text in wire.values()), "CT1_GPU_QUOTA_WIRE_FORMAT")
    used, reserved, total = (Decimal(wire[name][:-1]) for name in ("used", "reserved", "total"))
    require(reserved == 0 and total - used >= LIMITS["physical_gpus"] * LIMITS["seconds"],
            "CT1_GPU_QUOTA_OR_EXISTING_RESERVATION")
    return wire


def push_direct(client, request, notebook):
    """Submit exact reviewed bytes through the pinned official batch-run RPC."""
    require(request.get("authority") == AGENT_ROUTE and "owner_ui_slug" not in request,
            "CT1_OWNER_UI_SMOKE_REQUIRES_OWNER")
    from kagglesdk.kernels.types.kernels_api_service import ApiSaveKernelRequest
    from kagglesdk.kernels.types.kernels_enums import KernelExecutionType

    call = ApiSaveKernelRequest()
    call.slug = request["job"]
    call.new_title = request["job"].split("/", 1)[1]
    call.text = notebook.decode("utf-8")
    call.language, call.kernel_type = "python", "notebook"
    call.is_private, call.enable_gpu = True, True
    call.enable_tpu, call.enable_internet = False, False
    call.dataset_data_sources = [request["inputs"][role] for role in DIRECT_ROLES]
    call.session_timeout_seconds = LIMITS["seconds"]
    call.machine_shape = "NvidiaTeslaT4"
    call.kernel_execution_type = KernelExecutionType.SAVE_AND_RUN_ALL
    with client.build_kaggle_client() as remote:
        return remote.kernels.kernels_api_client.save_kernel(call)


def submit(request, seal, notebook, approved_notebook_sha, ledger):
    direct = request.get("authority") == AGENT_ROUTE
    expected = JOB + "-" + request["agent_attempt"]["attempt_id"] if direct else JOB
    require("owner_ui_slug" not in request and request["job"] == request["kaggle_owner"] + "/" + expected
            and request["version"] == 1,
            "CT1_OWNER_UI_SMOKE_REQUIRES_OWNER")
    require(sha256(notebook) == approved_notebook_sha, "CT1_EXACT_REVIEWED_SMOKE_NOTEBOOK")
    ledger.mkdir(parents=True, exist_ok=True)
    lock_root = ledger.parent if direct else ledger
    with lock(lock_root):
        if direct:
            known = {(r["job"], r["version"]) for r in request["agent_attempt"]["prior_attempts"]}
            # A local intent without an authenticated terminal/collection row
            # remains a hold even when the provider never returned a response.
            for child in lock_root.iterdir():
                if not child.is_dir() or child == ledger:
                    continue
                old_intent = safe(child, "push-intent.json")
                if old_intent.exists():
                    require(old_intent.stat().st_size <= 65536, "CT1_PRIOR_INTENT_BOUND")
                    old = strict_json(old_intent.read_bytes())["request"]
                    require((old["job"], old["version"]) in known, "CT1_UNRECONCILED_LOCAL_INTENT")
        intent = safe(ledger, "push-intent.json")
        stage = safe(ledger, "submission")
        require(not intent.exists() and not stage.exists(), "CT1_POSSIBLE_SUBMISSION_NO_RETRY")
        client = api()
        with bounded_http():
            observed = provider_inventory(client, request)
            stage.mkdir(exist_ok=False)
            write(stage / "kernel-metadata.json", {
                "id": request["job"], "title": expected if direct else JOB, "code_file": "smoke.ipynb",
                "language": "python", "kernel_type": "notebook", "is_private": True,
                "enable_gpu": True, "enable_tpu": False, "enable_internet": False,
                "dataset_sources": [request["inputs"][role] for role in (DIRECT_ROLES if direct else ROLES)],
            })
            write_bytes(stage / "smoke.ipynb", notebook)
            intent_sha = write(intent, {"kind": "PUSH_INTENT", "request": request, "request_sha256": seal,
                                        "notebook_sha256": approved_notebook_sha, "inventory": observed})
            reconciliation = {"kind": "PROVIDER_RESPONSE_REQUIRES_RECONCILIATION",
                              "expected_job": request["job"], "intent_sha256": intent_sha,
                              "automatic_retry": False}
            try:
                result = (push_direct(client, request, notebook) if direct else
                          client.kernels_push(str(stage), timeout=str(LIMITS["seconds"]), acc="NvidiaTeslaT4"))
            except Exception as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                write(safe(ledger, "submission-reconciliation.json"), {
                    **reconciliation, "exception_type": type(exc).__name__,
                    "http_status": status if type(status) is int else None,
                })
                raise
        rejected = {field: getattr(result, field) for field in
                    ("invalid_dataset_sources", "invalid_competition_sources",
                     "invalid_kernel_sources", "invalid_model_sources", "invalid_tags")
                    if getattr(result, field)}
        observed_ref = result.ref
        if direct and type(observed_ref) is str:
            observed_ref = observed_ref.removeprefix("/code/")
        if result.error or rejected or observed_ref != request["job"] or result.version_number != 1:
            write(safe(ledger, "submission-reconciliation.json"), {
                **reconciliation, "observed_ref": result.ref, "observed_version": result.version_number,
                "reported_error": result.error, "rejected": rejected,
            })
            raise ValueError("CT1_SUBMISSION_RESULT_UNCERTAIN_NO_RETRY")
        submitted = {"kind": "SUBMITTED", "job": request["job"], "version": 1,
                     "request_sha256": seal, "intent_sha256": intent_sha}
        write(safe(ledger, "submitted.json"), submitted)
    return submitted


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "submit"))
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--notebook-output", type=Path)
    parser.add_argument("--notebook-sha256")
    args = parser.parse_args()
    private = (PROJECT / "data/processed").resolve()
    path = args.request.resolve()
    require(path.is_relative_to(private) and path.is_file() and path.stat().st_size <= 32768,
            "CT1_LOCAL_BOUNDED_OPERATOR_REQUEST")
    request = strict_json(path.read_bytes())
    require(args.action == "prepare" or "owner_ui_slug" not in request, "CT1_OWNER_UI_SMOKE_REQUIRES_OWNER")
    bound, seal, notebook = prepare(request)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    require(head == bound["settings"]["source_commit"]
            and not subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT),
            "CT1_EXACT_CLEAN_OPERATOR_SOURCE")
    direct = bound["authority"] == AGENT_ROUTE
    require(sha256(source_payload(head, direct_smoke=True) if direct else source_payload(head)) == bound["settings"]["source_zip_sha256"],
            "CT1_REPRODUCIBLE_SOURCE_CAPSULE_REQUIRED")
    if args.action == "prepare":
        output = args.notebook_output
        require(output is not None and output.resolve().is_relative_to(private), "CT1_PRIVATE_NOTEBOOK_OUTPUT")
        receipt = {"notebook_sha256": write_bytes(output, notebook), "operator_request_sha256": seal}
    else:
        ledger = LEDGER + "/agent-direct/" + bound["agent_attempt"]["attempt_id"] if direct else LEDGER
        receipt = submit(bound, seal, notebook, args.notebook_sha256, safe(PROJECT, ledger))
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
