"""End-to-end smoke test.

Assumes `uvicorn app.main:app --port 8000` is running against a reachable
PostgreSQL. Exercises every endpoint plus ownership isolation and the list-based
PDF merge, printing a PASS/FAIL line per check.
"""

import io
import sys

import httpx
from pypdf import PdfWriter

BASE = "http://localhost:8000"
results: list[tuple[bool, str]] = []


def check(condition: bool, label: str) -> None:
    results.append((condition, label))
    print(f"[{'PASS' if condition else 'FAIL'}] {label}")


def make_pdf(pages: int) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


with httpx.Client(base_url=BASE, timeout=10.0) as c:
    # AUTH
    r = c.post(
        "/register", json={"email": "alice@example.com", "password": "secret", "name": "Alice"}
    )
    check(r.status_code == 201, f"register Alice -> 201 (got {r.status_code})")
    alice_eid = r.json().get("external_id")
    check(isinstance(alice_eid, int), f"Alice external_id is int ({alice_eid})")

    r = c.post("/register", json={"email": "alice@example.com", "password": "secret"})
    check(r.status_code == 409, f"duplicate register -> 409 (got {r.status_code})")

    r = c.post("/register", json={"email": "bob@example.com", "password": "hunter2"})
    bob_eid = r.json().get("external_id")
    check(r.status_code == 201 and bob_eid != alice_eid, f"Bob unique external_id ({bob_eid})")

    r = c.post("/login", json={"email": "alice@example.com", "password": "wrong"})
    check(r.status_code == 401, f"login wrong password -> 401 (got {r.status_code})")

    r = c.post("/login", json={"email": "alice@example.com", "password": "secret"})
    check(r.status_code == 200, f"login Alice -> 200 (got {r.status_code})")
    alice_token = r.json()["token"]
    bob_token = c.post("/login", json={"email": "bob@example.com", "password": "hunter2"}).json()[
        "token"
    ]

    r = c.get("/introspect", headers={"Auth": alice_token})
    check(
        r.status_code == 200 and r.json()["external_id"] == alice_eid,
        "introspect returns Alice's external_id",
    )
    check(
        "password" not in r.json() and "password_hash" not in r.json(),
        "introspect never leaks password",
    )
    check(
        c.get("/introspect", headers={"Auth": "bad"}).status_code == 401,
        "introspect bad token -> 401",
    )

    # FILES
    ah = {"Auth": alice_token}
    r = c.post("/files", headers=ah, json={"filename": "doc1.pdf", "description": "first"})
    check(r.status_code == 201, f"create file metadata -> 201 (got {r.status_code})")
    f1 = r.json()["id"]
    f2 = c.post("/files", headers=ah, json={"filename": "doc2.pdf"}).json()["id"]
    f3 = c.post("/files", headers=ah, json={"filename": "doc3.pdf"}).json()["id"]

    r = c.get(f"/files/{f1}", headers=ah)
    check(r.status_code == 200 and r.json()["owner_id"] == alice_eid, "get file shows owner_id")
    check(r.json()["has_content"] is False, "no content before upload")

    check(
        c.post(
            f"/files/{f1}", headers=ah, files={"file": ("d1.pdf", make_pdf(1), "application/pdf")}
        ).status_code
        == 200,
        "upload content f1",
    )
    check(
        c.post(
            f"/files/{f2}", headers=ah, files={"file": ("d2.pdf", make_pdf(2), "application/pdf")}
        ).status_code
        == 200,
        "upload content f2",
    )
    check(
        c.post(
            f"/files/{f3}", headers=ah, files={"file": ("d3.pdf", make_pdf(3), "application/pdf")}
        ).status_code
        == 200,
        "upload content f3",
    )

    r = c.get(f"/files/{f1}", headers=ah)
    check(r.json()["has_content"] and r.json()["size_bytes"] > 0, "content reported after upload")

    r = c.get("/files", headers=ah)
    check(r.status_code == 200 and len(r.json()) == 3, f"Alice lists 3 files (got {len(r.json())})")

    # isolation
    bh = {"Auth": bob_token}
    check(c.get(f"/files/{f1}", headers=bh).status_code == 403, "Bob reading Alice's file -> 403")
    check(len(c.get("/files", headers=bh).json()) == 0, "Bob listing empty (isolation)")
    check(c.get("/files/9999", headers=ah).status_code == 404, "unknown file -> 404")

    # MERGE (list of several ids)
    r = c.post("/files/merge", headers=ah, json={"file_ids": [f1, f2, f3]})
    check(r.status_code == 201, f"merge 3 PDFs -> 201 (got {r.status_code})")
    merged = r.json()["id"]
    check(
        c.get(f"/files/{merged}", headers=ah).json()["content_type"] == "application/pdf",
        "merged file is PDF",
    )
    check(
        c.post("/files/merge", headers=ah, json={"file_ids": [f1]}).status_code == 400,
        "merge <2 files -> 400",
    )
    check(
        c.post("/files/merge", headers=bh, json={"file_ids": [f1, f2]}).status_code == 403,
        "Bob merging Alice's files -> 403",
    )

    # DELETE
    check(c.delete(f"/files/{f1}", headers=ah).status_code == 200, "delete f1 -> 200")
    check(c.get(f"/files/{f1}", headers=ah).status_code == 404, "deleted file gone -> 404")

    # LOGOUT
    check(c.post("/logout", headers=ah).status_code == 200, "logout -> 200")
    check(c.get("/introspect", headers=ah).status_code == 401, "token invalid after logout")
    check(c.get("/files", headers=ah).status_code == 401, "files rejects revoked token")

passed = sum(1 for ok, _ in results if ok)
print(f"\n{passed}/{len(results)} checks passed.")
sys.exit(0 if passed == len(results) else 1)
