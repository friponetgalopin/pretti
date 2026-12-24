"""CLI de prod : `uv run pretti serve|init|code`. stack-deploy appelle `init` à chaque déploiement, systemd `serve`."""

import argparse
import sys

from app import config, db


def show_code(renew: bool) -> None:
    """Affiche le code d'accès. Jamais hors d'un terminal : il finirait dans un journal."""
    if not sys.stdout.isatty():
        sys.exit("✖ Le code ne s'affiche que dans un terminal interactif (ssh -t).")
    db.init()
    conn = db.connect()
    if renew:
        db.set_setting(conn, "access_code", db.new_access_code())
    print(f"Code d'accès : {db.setting(conn, 'access_code')}")
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="pretti")
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve", help="lance le serveur")
    serve.add_argument("--host", default=config.HOST)
    serve.add_argument("--port", type=int, default=config.PORT)
    sub.add_parser("init", help="crée ou met à jour la base (idempotent)")
    code = sub.add_parser("code", help="affiche le code d'accès (terminal interactif)")
    code.add_argument("--nouveau", action="store_true", help="en tire un nouveau : tout le monde devra le saisir")
    args = parser.parse_args()

    if args.cmd == "init":
        db.init()
        print(f"✔ Base prête : {config.DB_PATH}")
    elif args.cmd == "code":
        show_code(args.nouveau)
    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("app.main:app", host=args.host, port=args.port, proxy_headers=True, forwarded_allow_ips="127.0.0.1")
