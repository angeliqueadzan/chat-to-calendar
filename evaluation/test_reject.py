"""
Uji penolakan evaluator dengan output sintetis yang salah, lewat server Ollama tiruan.
Berjalan pada SALINAN repo sementara; hasilnya bukan hasil model.

    python evaluation/test_reject.py
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = ["is_event", "nama_acara", "tanggal", "waktu_mulai", "waktu_selesai", "lokasi", "pic", "catatan"]
EVENT = dict(zip(KEYS, [True, "X", None, "09:00", None, None, None, None]))
NON = dict(zip(KEYS, [False] + [None] * 7))
BROKEN = {
    "fake-fence": "```json\n" + json.dumps(NON) + "\n```",
    "fake-keyhilang": json.dumps({k: v for k, v in NON.items() if k != "catatan"}),
    "fake-nonevent-terisi": json.dumps({**NON, "lokasi": "GKU"}),
    "fake-waktu": json.dumps({**EVENT, "waktu_mulai": "9.00"}),
}


class FakeOllama(BaseHTTPRequestHandler):
    def reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply({"models": [{"name": f"{n}:latest", "digest": "sintetis"} for n in BROKEN]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.reply({"message": {"content": BROKEN[req["model"]]}})

    def log_message(self, *args):
        pass


def run(repo, *args):
    p = subprocess.run([sys.executable, "evaluation/evaluate.py", *args], cwd=repo, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main():
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns("results", ".git", "__pycache__", "*.gguf", "*venv"))
        for name in BROKEN:
            code, out = run(repo, "--test", "unseen", "--stage", "after", "--model", name,
                            "--ollama-url", url, "--run-name", name)
            assert code == 0, out
            data = json.loads((repo / f"evaluation/results/{name}/eval_after.json").read_text(encoding="utf-8"))
            strict, relaxed = (data[m]["score"]["json_valid"] for m in ("strict", "relaxed"))
            reason = data["results"][0]["strict"]["alasan_ditolak"]
            assert data["meta"]["backend"] == "ollama" and strict == 0, (name, strict)
            print(f"LOLOS UJI {name}: strict {strict:.0%}, relaxed {relaxed:.0%}, alasan {reason}")

        code, out = run(repo, "--test", "unseen", "--stage", "before", "--model", "tidak-ada", "--ollama-url", url)
        assert code != 0 and "tidak ditemukan" in out, out
        print("LOLOS UJI model tidak ada di Ollama: ditolak")

        test = repo / "data/processed/test.jsonl"
        original = test.read_bytes()
        test.write_bytes(original.replace(b'"09:00\\"', b'"09:01\\"', 1))
        assert hashlib.sha256(test.read_bytes()).digest() != hashlib.sha256(original).digest()
        code, out = run(repo, "--test", "unseen", "--stage", "before", "--model", "fake-fence", "--ollama-url", url)
        assert code != 0 and "hash" in out, out
        print("LOLOS UJI satu label diubah setelah freeze: ditolak (hash)")
    server.shutdown()


if __name__ == "__main__":
    main()
