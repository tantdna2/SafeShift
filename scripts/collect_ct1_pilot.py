"""Read-only terminal/source/output collection for one Owner pilot attempt.

No upload or submit method exists here. A collected archive is custody evidence,
not an automatic scientific PASS or permission for another job.
"""
from argparse import ArgumentParser
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from unittest.mock import patch
from zipfile import ZipFile

from safeshift import ct1_pilot as pilot
from safeshift.pilot.artifacts import verify_archive


def notebook_owner(raw):
    doc = pilot.decode(raw)
    cells = [c for c in doc["cells"] if c.get("id") == "owner-settings" and c.get("cell_type") == "code"]
    pilot.require(len(cells) == 1, "PILOT_NOTEBOOK_SETTINGS")
    values = {}
    for node in ast.parse("".join(cells[0]["source"])).body:
        pilot.require(isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name),
                      "PILOT_LITERAL_NOTEBOOK_SETTINGS")
        name = node.targets[0].id
        pilot.require(name not in values, "PILOT_DUPLICATE_SETTING")
        values[name] = ast.literal_eval(node.value)
    owner = values["OWNER"]
    pilot.require(owner["route"] == pilot.ROUTE and owner["execution_actor"] == "OWNER_UI_ONLY"
                  and pilot.ATTEMPT.fullmatch(owner["attempt_id"]), "PILOT_COLLECTION_ROUTE")
    return owner


def save(path, raw):
    if path.exists():
        pilot.require(pilot.read_regular(path, max(len(raw), 1)) == raw, "PILOT_COLLECTION_EXISTING_DIFFERENT")
        return
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def collect(job, version, notebook_path, output, *, verify_only=False):
    import requests
    from safeshift.internvl3763_operator import api, check_sdk, code_hash
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest, ApiListKernelSessionOutputRequest
    check_sdk()
    import re
    pilot.require(re.fullmatch(r"nguynanhtn/[a-z0-9-]+", job) is not None
                  and type(version) is int and 0 < version < 1000, "PILOT_COLLECTION_JOB_VERSION")
    expected = pilot.read_regular(notebook_path, 950000)
    owner = notebook_owner(expected)
    target = owner["attempt_id"] + ".zip"
    original_send = requests.Session.send

    def guard(session, request, **kwargs):
        u = urlsplit(request.url)
        pilot.require(u.scheme == "https" and u.hostname and not u.username and not u.password, "PILOT_HTTP_TARGET")
        if u.hostname == "api.kaggle.com":
            pilot.require(u.path.rsplit("/", 1)[-1] in ("GetKernel", "GetKernelSessionStatus", "ListKernelSessionOutput"),
                          "PILOT_READONLY_RPC")
        else:
            pilot.require(request.method == "GET" and u.hostname.endswith((".googleapis.com", ".googleusercontent.com", ".kaggleusercontent.com"))
                          and "Authorization" not in request.headers and "Cookie" not in request.headers, "PILOT_DOWNLOAD_HOST_HEADERS")
        pilot.require(all(a.max_retries.total == 0 for a in session.adapters.values()), "PILOT_NO_HTTP_RETRY")
        kwargs.update(timeout=(8, 40), allow_redirects=False)
        return original_send(session, request, **kwargs)

    def download(item, limit):
        payload = bytearray()
        with requests.Session() as session:
            session.trust_env = False
            req = requests.Request("GET", item.url, headers={"Accept-Encoding": "identity"}).prepare()
            with session.send(req, stream=True, verify=True, cert=None, proxies={}) as response:
                pilot.require(response.status_code == 200, "PILOT_DOWNLOAD_STATUS")
                for chunk in response.iter_content(65536):
                    payload.extend(chunk)
                    pilot.require(len(payload) <= limit, "PILOT_DOWNLOAD_BOUND")
        return bytes(payload)

    with patch.object(requests.Session, "send", guard):
        client = api()
        pilot.require(client.get_config_value(client.CONFIG_NAME_USER) == "nguynanhtn", "PILOT_OWNER_ACCOUNT")
        status = "NOT_CHECKED_SAVED_SOURCE_ONLY" if verify_only else str(client.kernels_status(job + "/" + str(version)).status).split(".")[-1]
        if not verify_only:
            pilot.require(status in ("COMPLETE", "ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED"), "PILOT_NOT_TERMINAL")
        with client.build_kaggle_client() as remote:
            q = ApiGetKernelRequest()
            q.user_name, q.kernel_slug = job.split("/")
            latest = remote.kernels.kernels_api_client.get_kernel(q)
            pilot.require(latest.metadata.current_version_number == version, "PILOT_NEWER_VERSION_UNRECONCILED")
            q.version_label = "v" + str(version)
            k = remote.kernels.kernels_api_client.get_kernel(q)
            m = k.metadata
            pilot.require(m.ref == job and m.current_version_number == version and m.is_private is True
                          and m.enable_gpu is True and m.enable_tpu is False and m.enable_internet is False
                          and m.machine_shape == "NvidiaTeslaT4", "PILOT_PROVIDER_SETTINGS")
            source = k.blob.source.encode()
            pilot.require(len(source) <= 2**20 and code_hash(pilot.decode(source)) == code_hash(pilot.decode(expected)), "PILOT_PROVIDER_CODE")
            if verify_only:
                receipt = {"utc": datetime.now(timezone.utc).isoformat(), "job": job, "version": version,
                           "status": "SAVED_CODE_AND_SETTINGS_MATCH_ONLY", "private": True, "enable_gpu": True,
                           "enable_internet": False, "machine_shape": "NvidiaTeslaT4", "provider_mutations": 0,
                           "code_sha256": code_hash(pilot.decode(source)), "provider_source_sha256": pilot.digest(source),
                           "execution_authority": "NOT_GRANTED_BY_VERIFIER", "native_environment": "NOT_OBSERVED",
                           "input_versions": "REQUIRES_SEPARATE_DATASET_RECEIPTS_AND_VM_CONTENT_SEALS"}
                output.mkdir(parents=True, exist_ok=False)
                save(output / "saved-code.ipynb", source)
                save(output / "saved-settings.json", pilot.encode(receipt))
                return receipt
            files, logs, token, seen = {}, [], None, set()
            for _ in range(16):
                q = ApiListKernelSessionOutputRequest()
                q.user_name, q.kernel_slug = job.split("/")
                q.version_label = "v" + str(version)
                client._set_paging(q, 200, token)
                batch = remote.kernels.kernels_api_client.list_kernel_session_output(q)
                if batch.log:
                    logs.append(batch.log)
                pilot.require(sum(len(s.encode()) for s in logs) <= 16 * 2**20, "PILOT_PROVIDER_LOG_BOUND")
                for item in batch.files or []:
                    name = PurePosixPath(item.file_name)
                    pilot.require(not name.is_absolute() and ".." not in name.parts and ":" not in item.file_name
                                  and "\\" not in item.file_name and item.file_name not in files, "PILOT_PROVIDER_OUTPUT_PATH")
                    files[item.file_name] = item
                token = batch.next_page_token
                if not token:
                    break
                pilot.require(token not in seen, "PILOT_PROVIDER_PAGING_LOOP")
                seen.add(token)
            else:
                raise ValueError("PILOT_PROVIDER_INVENTORY_BOUND")
        output.mkdir(parents=True, exist_ok=True)
        save(output / "provider-code.ipynb", source)
        save(output / "provider.log", "\n".join(logs).encode())
        save(output / "output-inventory.json", pilot.encode(sorted(files)))
        archives = []
        if target in files:
            side = target + ".sha256.json"
            pilot.require(side in files, "PILOT_ARCHIVE_SIDECAR_REQUIRED")
            raw, seal_raw = download(files[target], pilot.ARCHIVE_BYTES), download(files[side], 65536)
            seal = pilot.decode(seal_raw)
            pilot.require(pilot.digest(raw) == seal["sha256"], "PILOT_COLLECTION_ZIP_SHA")
            save(output / target, raw)
            save(output / side, seal_raw)
            with ZipFile(output / target) as archive:
                pilot.archive_inventory(archive)
            hashes = verify_archive(output / target)
            pilot.require(len(hashes) + 1 == seal["members"], "PILOT_ARCHIVE_MEMBER_COUNT")
            archives = [{"file": target, "bytes": len(raw), "sha256": pilot.digest(raw), "inner_hashes": len(hashes)}]
        receipt = {"utc": datetime.now(timezone.utc).isoformat(), "job": job, "version": version, "status": status,
                   "reconciled": True, "code_sha256": code_hash(pilot.decode(source)), "provider_source_sha256": pilot.digest(source),
                   "private": True, "enable_gpu": True, "enable_internet": False, "machine_shape": "NvidiaTeslaT4",
                   "collection_scope": "AUTHENTICATED_TERMINAL_SOURCE_AND_AVAILABLE_OUTPUTS", "archives": archives,
                   "input_ref_evidence": "VM_CONTENT_SEALS_REQUIRED; GETKERNEL_INPUT_REFS_NOT_VERSION_PROOF",
                   "scientific_success": False, "refund": False, "provider_mutations": 0}
        save(output / "collection.json", pilot.encode(receipt))
        return receipt


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--job", required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true", help="read saved code/settings before Owner Run; no output collection")
    a = parser.parse_args()
    print(json.dumps(collect(a.job, a.version, a.notebook, a.output, verify_only=a.verify_only)))


if __name__ == "__main__":
    main()
