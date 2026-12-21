#!/usr/bin/env python3
# MAGI — Promove código validado da branch experimental para main filtrando .deployignore.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Cria um commit limpo (ou PR branch) para `main` a partir de `experimental`."""
import argparse
import fnmatch
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REQUIRED_DEPLOY_PATHS = (
    "pyproject.toml",
    "MANIFEST.in",
    "magi/__init__.py",
    "Magi_source/__init__.py",
    "tools/check_wheel.py",
)


def run_git(*args, input_bytes=None, env=None, check=True):
    """Executa comando git retornando stdout em bytes ou texto."""
    proc = subprocess.run(
        ["git", *args],
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} falhou ({proc.returncode}): "
            f"{proc.stderr.decode('utf-8', errors='replace').strip()}"
        )
    return proc


def load_deployignore(source_ref):
    """Lê padrões de exclusão de `.deployignore` no commit de origem."""
    proc = run_git("show", f"{source_ref}:.deployignore", check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Arquivo `.deployignore` não encontrado em `{source_ref}`.")
    patterns = []
    for raw in proc.stdout.decode("utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    return patterns


def is_ignored(path, patterns):
    """Retorna True se `path` corresponder a alguma regra de `.deployignore`."""
    for pattern in patterns:
        norm = pattern.lstrip("/")
        if norm.endswith("/"):
            if path.startswith(norm) or path == norm.rstrip("/"):
                return True
        elif "/" in norm:
            if fnmatch.fnmatch(path, norm) or path.startswith(norm.rstrip("/") + "/"):
                return True
        else:
            if fnmatch.fnmatch(path, norm) or any(
                fnmatch.fnmatch(part, norm) for part in path.split("/")
            ):
                return True
    return False


def list_tree_entries(ref):
    """Lista entradas (mode, type, oid, path) recursivamente em `ref`."""
    raw = run_git("ls-tree", "-r", "-z", ref).stdout
    entries = []
    for record in raw.split(b"\x00"):
        if not record:
            continue
        meta, path_bytes = record.split(b"\t", 1)
        mode, obj_type, oid = meta.decode("ascii").split(" ")
        entries.append((mode, obj_type, oid, path_bytes.decode("utf-8")))
    return entries


def filter_entries(entries, patterns):
    """Filtra entradas da árvore removendo caminhos listados em `.deployignore`."""
    kept = [entry for entry in entries if not is_ignored(entry[3], patterns)]
    kept_paths = {entry[3] for entry in kept}
    missing = [req for req in REQUIRED_DEPLOY_PATHS if req not in kept_paths]
    if missing:
        raise RuntimeError(f"Arquivos obrigatórios ausentes após filtragem: {', '.join(missing)}")
    return kept


def build_filtered_tree(kept):
    """Monta tree Git filtrada em índice temporário sem tocar no working tree."""
    index_lines = "".join(f"{mode} {oid}\t{path}\n" for mode, _, oid, path in kept).encode("utf-8")
    with tempfile.TemporaryDirectory() as tmpdir:
        idx_path = Path(tmpdir) / "index"
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(idx_path)
        run_git("update-index", "--index-info", input_bytes=index_lines, env=env)
        tree_oid = run_git("write-tree", env=env).stdout.decode("ascii").strip()
    return tree_oid


def summarize_diff(target_ref, kept_entries):
    """Compara caminhos da árvore alvo com a árvore filtrada."""
    target_map = {path: oid for _, _, oid, path in list_tree_entries(target_ref)}
    source_map = {path: oid for _, _, oid, path in kept_entries}
    added = sorted(set(source_map) - set(target_map))
    removed = sorted(set(target_map) - set(source_map))
    modified = sorted(p for p in set(source_map) & set(target_map) if source_map[p] != target_map[p])
    return added, modified, removed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="experimental", help="Ref de origem (padrão: experimental)")
    parser.add_argument("--target", default="main", help="Ref de destino deployed (padrão: main)")
    parser.add_argument(
        "--mode",
        choices=("pr", "main"),
        default="pr",
        help="`pr` atualiza branch intermediária para PR; `main` atualiza a branch main diretamente.",
    )
    parser.add_argument("--branch", default="promote/to-main", help="Nome da branch de PR no modo `pr`.")
    parser.add_argument("--tag", help="Cria tag anotada (ex: v0.3.0) no modo `main`.")
    parser.add_argument("--push", action="store_true", help="Envia branch (e tag) ao remoto `origin`.")
    parser.add_argument("--dry-run", action="store_true", help="Mostra diferenças sem alterar refs Git.")
    args = parser.parse_args(argv)

    source_sha = run_git("rev-parse", "--verify", args.source).stdout.decode("ascii").strip()
    target_sha = run_git("rev-parse", "--verify", args.target).stdout.decode("ascii").strip()
    target_tree = run_git("rev-parse", f"{target_sha}^{{tree}}").stdout.decode("ascii").strip()

    patterns = load_deployignore(source_sha)
    entries = list_tree_entries(source_sha)
    kept = filter_entries(entries, patterns)

    added, modified, removed = summarize_diff(target_sha, kept)
    print(f"Origem: {args.source} ({source_sha[:8]}) | Destino: {args.target} ({target_sha[:8]})")
    print(f"Arquivos mantidos: {len(kept)} | Adicionados: {len(added)} | Modificados: {len(modified)} | Removidos: {len(removed)}")

    if not (added or modified or removed):
        print("Nenhuma diferença funcional na árvore filtrada: destino já está atualizado.")
        return 0

    if args.dry_run:
        for label, items in (("+", added), ("~", modified), ("-", removed)):
            for item in items[:25]:
                print(f"  {label} {item}")
            if len(items) > 25:
                print(f"  {label} ... (+{len(items) - 25} arquivos)")
        return 0

    filtered_tree = build_filtered_tree(kept)
    if filtered_tree == target_tree:
        print("Nenhuma diferença funcional na árvore filtrada: destino já está atualizado.")
        return 0

    commit_msg = (
        f"chore(release): promote validated changes from {args.source} ({source_sha[:8]})\n\n"
        f"Promovido automaticamente via tools/promote_to_main.py aplicando .deployignore."
    )
    new_commit = run_git(
        "commit-tree", filtered_tree, "-p", target_sha, "-m", commit_msg
    ).stdout.decode("ascii").strip()

    dest_branch = args.branch if args.mode == "pr" else "main"
    current_branch = run_git("rev-parse", "--abbrev-ref", "HEAD").stdout.decode("utf-8").strip()
    if current_branch == dest_branch:
        raise RuntimeError(
            f"Você está atualmente na branch `{dest_branch}`. Troque para `experimental` antes de promover."
        )

    run_git("branch", "-f", dest_branch, new_commit)
    print(f"Branch `{dest_branch}` atualizada para {new_commit[:8]}.")

    if args.tag:
        if args.mode != "main":
            raise RuntimeError("`--tag` só deve ser usado com `--mode main`.")
        run_git("tag", "-a", args.tag, new_commit, "-m", f"MAGI {args.tag}")
        print(f"Tag `{args.tag}` criada em {new_commit[:8]}.")

    if args.push:
        if dest_branch == "main":
            run_git("push", "origin", dest_branch)
        else:
            run_git("push", "--force-with-lease", "origin", dest_branch)
        print(f"Branch `{dest_branch}` enviada para `origin`.")
        if args.tag:
            run_git("push", "origin", args.tag)
            print(f"Tag `{args.tag}` enviada para `origin`.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
