"""CLI de prod : `uv run __p__ serve|init`. stack-deploy appelle `init` à chaque déploiement, systemd `serve`."""

import argparse

from app import config, db


def main() -> None:
    parser = argparse.ArgumentParser(prog="__p__")
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve", help="lance le serveur")
    serve.add_argument("--host", default=config.HOST)
    serve.add_argument("--port", type=int, default=config.PORT)
    sub.add_parser("init", help="crée ou met à jour la base (idempotent)")
    args = parser.parse_args()

    if args.cmd == "init":
        db.init()
        print(f"✔ Base prête : {config.DB_PATH}")
    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("app.main:app", host=args.host, port=args.port, proxy_headers=True, forwarded_allow_ips="127.0.0.1")
