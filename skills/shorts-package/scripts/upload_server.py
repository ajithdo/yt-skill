#!/usr/bin/env python3
"""Serve one folder on http://127.0.0.1:8765 so a YouTube Studio page in the browser can fetch the
video and cover files and hand them to Studio's file inputs (browser tools usually can't upload a
local file directly).

  python upload_server.py production/<slug>        (Ctrl+C or stop the task when the upload is done)

It sends the two headers Studio's page needs to read from localhost:
  Access-Control-Allow-Origin: https://studio.youtube.com
  Access-Control-Allow-Private-Network: true
Only files inside the folder are served, and only to this computer (127.0.0.1).

In the Studio page (signed in by the user, after checking the channel ID in the URL), run JS like:
  const r = await fetch('http://127.0.0.1:8765/' + encodeURIComponent(name));
  const f = new File([await r.blob()], name, {type: 'video/mp4'});
  const dt = new DataTransfer(); dt.items.add(f);
  const input = document.querySelector('input[type=file][name=Filedata]');
  input.files = dt.files; input.dispatchEvent(new Event('change', {bubbles: true}));
Name the File exactly as the video title, so the uploaded file carries the title. The cover goes to
the Thumbnail section's file input the same way (type image/jpeg).
"""
import argparse
import functools
import http.server
from pathlib import Path

ORIGIN = 'https://studio.youtube.com'


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', ORIGIN)
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def list_directory(self, path):
        self.send_error(403, 'directory listing disabled')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--port', type=int, default=8765)
    a = ap.parse_args()
    folder = Path(a.folder).resolve()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', a.port),
                                             functools.partial(Handler, directory=str(folder)))
    print(f'Serving {folder} at http://127.0.0.1:{a.port}/ for {ORIGIN} (Ctrl+C to stop)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
