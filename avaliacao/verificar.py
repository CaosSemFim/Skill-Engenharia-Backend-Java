"""Verifica o pacote extraído e executa os ensaios locais selecionados."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


SKILLS = ("backend-java-spring", "backend-postgresql", "backend-redis", "backend-kafka")


def check_structure(root):
    manifest = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if manifest.get("name") != "backend-quatro-skills":
        raise ValueError("Nome de plugin inesperado no manifesto.")
    skills_root = root / "skills"
    required = ("USO.md", "avaliacao/pedidos.md", "avaliacao/rubrica.md", "avaliacao/resultados.md")
    for item in required:
        if not (root / item).is_file():
            raise ValueError(f"Arquivo ausente: {item}")
    if {p.parent.name for p in skills_root.glob("*/SKILL.md")} != set(SKILLS):
        raise ValueError("O pacote deve conter as quatro especialidades previstas.")
    for name in SKILLS:
        folder = skills_root / name
        entry = (folder / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"\A---\n(.*?)\n---\n", entry, re.S)
        if not front:
            raise ValueError(f"Frontmatter ausente em {name}")
        fields = dict(line.split(": ", 1) for line in front[1].splitlines())
        if fields.get("name") != name or not 1 <= len(fields.get("description", "").strip()) <= 1024:
            raise ValueError(f"Metadados inválidos em {name}")
        guides = sorted((folder / "references").glob("*.md"))
        if not guides or any(f"({guide.relative_to(folder).as_posix()})" not in entry for guide in guides):
            raise ValueError(f"Guia sem link direto na entrada de {name}")
    for page in sorted(root.rglob("*.md")):
        contents = page.read_text(encoding="utf-8")
        for ref in re.findall(r"\[[^\]]+\]\(([^)]+)\)", contents):
            target = urlsplit(ref)
            if target.scheme in ("http", "https") or (not target.path and target.fragment):
                continue
            if target.scheme or target.netloc or Path(target.path).is_absolute() or not target.path:
                raise ValueError(f"Link não portátil em {page.name}: {ref}")
            path = (page.parent / target.path).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Link local inválido em {page.name}: {ref}")
            if page.is_relative_to(skills_root):
                package = page.relative_to(skills_root).parts[0]
                if not path.is_relative_to(skills_root / package):
                    raise ValueError(f"Dependência externa à pasta {package}: {ref}")
    print("OK: quatro entradas e seus links locais.")


def check_local(root):
    import sqlite3

    if sys.version_info < (3, 10) or sqlite3.sqlite_version_info < (3, 35):
        raise RuntimeError("Para --ensaios, use Python 3.10+ com SQLite 3.35+.")
    for script in ("http_idempotencia.py", "redis_frescor.py", "kafka_reentrega.py"):
        subprocess.run([sys.executable, "-I", str(root / "avaliacao" / script)],
                       check=True, cwd=root, timeout=90)
    guide = root / "skills" / "backend-java-spring" / "references" / "integracao.md"
    examples = re.findall(r"```python\n(.*?)\n```", guide.read_text(encoding="utf-8"), re.S)
    if len(examples) != 1:
        raise ValueError("Exemplo de reconstrução ausente ou ambíguo.")
    subprocess.run([sys.executable, "-I", "-"], input=examples[0], text=True, check=True, timeout=15)
    print("OK: lacuna de replay reproduzida e reconstrução comparada no mesmo corte.")


def check_lua(root):
    for command in ("lua5.4", "lua5.3", "texlua", "lua"):
        runtime = shutil.which(command)
        if runtime:
            subprocess.run([runtime, str(root / "avaliacao" / "quota.lua")],
                           cwd=root, check=True, timeout=15)
            return
    raise RuntimeError("Para --lua, disponibilize Lua 5.3/5.4 ou texlua compatível.")


def check_java(root):
    java = shutil.which("java")
    if not java:
        raise RuntimeError("Para --java, disponibilize um JDK 17+ com lançamento de arquivo-fonte.")
    guide = root / "skills" / "backend-java-spring" / "references" / "java-spring.md"
    source = re.search(r"```java\n(.*?)\n```", guide.read_text(encoding="utf-8"), re.S)[1]
    original = "LocalDate.now(relogio.withZone(zona)).isAfter(limite)"
    if source.count(original) != 1:
        raise ValueError("Atualize o teste de mutação para o novo exemplo Java.")
    variants = {
        "exemplo": original,
        "ignora fuso e usa UTC": "LocalDate.now(relogio.withZone(ZoneOffset.UTC)).isAfter(limite)",
        "fixa São Paulo": 'LocalDate.now(relogio.withZone(ZoneId.of("America/Sao_Paulo"))).isAfter(limite)',
        "vence no início do dia": "!LocalDate.now(relogio.withZone(zona)).isBefore(limite)",
    }
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Vencimento.java"
        for label, expression in variants.items():
            path.write_text(source.replace(original, expression), encoding="utf-8")
            run = subprocess.run([java, str(path)], capture_output=True, text=True, timeout=60)
            expected = (run.returncode == 0 if label == "exemplo"
                        else run.returncode != 0 and "AssertionError" in run.stderr)
            if not expected:
                raise RuntimeError(f"Resultado inesperado em {label}: {run.stderr}")
            print(f"OK: {label}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ensaios", action="store_true", help="executa os exercícios locais em Python")
    parser.add_argument("--java", action="store_true", help="executa o exemplo e os controles de regressão")
    parser.add_argument("--lua", action="store_true", help="executa a simulação do contador a partir do guia")
    args = parser.parse_args()
    package_root = Path(__file__).resolve().parents[1]
    check_structure(package_root)
    if args.ensaios:
        check_local(package_root)
    if args.java:
        check_java(package_root)
    if args.lua:
        check_lua(package_root)
