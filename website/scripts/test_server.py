"""Mount the build at the same path used by the target static host."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    path = os.environ.get("GUIDE_BASE", "").strip("/")
    root = Path("dist").resolve()
    if path:
        dest = Path(tmp) / path
        if ".." in dest.parts:
            raise ValueError("Invalid project path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(root, target_is_directory=True)
        root = Path(tmp)
    os.chdir(root)
    class Handler(SimpleHTTPRequestHandler):
        def copyfile(self, source, outputfile):
            # Browser navigation may cancel an in-flight image request.
            try:
                super().copyfile(source, outputfile)
            except (BrokenPipeError, ConnectionResetError):
                return

        def log_message(self, *args):
            pass
    ThreadingHTTPServer(("127.0.0.1", 15805), Handler).serve_forever()
