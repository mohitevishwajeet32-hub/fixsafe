"""Checks the skill format, and that versions, numbers and links in the repo agree."""
import json
import os
import re
import sys

skills = os.path.join(os.path.dirname(__file__), "..", "skills")
errors = []
for folder in sorted(os.listdir(skills)):
    root = os.path.join(skills, folder)
    text = open(os.path.join(root, "SKILL.md"), encoding="utf-8").read()
    front = text.split("---")[1]
    name = re.search(r"^name: (.+)$", front, re.M).group(1)
    desc = re.search(r"^description: (.+)$", front, re.M).group(1)
    compat = re.search(r"^compatibility: (.+)$", front, re.M).group(1)
    if name != os.path.basename(os.path.normpath(root)) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errors.append(folder + ": " + "name must match the folder")
    if not 0 < len(desc) <= 1024:
        errors.append(folder + ": description is %d characters" % len(desc))
    if re.search(r"[<>]|: ", desc):
        errors.append(folder + ": " + "description has characters some tools cannot read")
    if len(compat) > 500:
        errors.append(folder + ": " + "compatibility is too long")
    if text.count("\n") > 500:
        errors.append(folder + ": " + "SKILL.md is too long")
    linked = set(re.findall(r"`((?:references|assets|scripts)/[\w.-]+)`", text)) | set(re.findall(r"(scripts/[\w.-]+\.py)", text))
    for path in linked:
        if not os.path.isfile(os.path.join(root, path)):
            errors.append(folder + ": " + "missing file: " + path)
    refs = os.path.join(root, "references")
    for f in os.listdir(refs) if os.path.isdir(refs) else []:
        if "references/" + f not in linked:
            errors.append(folder + ": " + "never mentioned in SKILL.md: " + f)
    version = re.search(r'^  version: "(.+)"$', front, re.M).group(1)

repo = os.path.join(os.path.dirname(__file__), "..")


def read(*path):
    with open(os.path.join(repo, *path), encoding="utf-8") as f:
        return f.read()


for tool in (".claude-plugin", ".codex-plugin"):
    if json.loads(read(tool, "plugin.json"))["version"] != version:
        errors.append(tool + "/plugin.json has a different version from SKILL.md")
if "## %s " % version not in read("CHANGELOG.md"):
    errors.append("CHANGELOG.md does not mention version " + version)
checks = len(re.findall(r"^- \*\*[A-Z]{3}-\d+\*\*", read("skills", "fixsafe", "references", "checklist.md"), re.M))
if "%d checks" % checks not in read("README.md"):
    errors.append("README.md gives the wrong number of checks. There are %d" % checks)
for page in ("README.md", "CONTRIBUTING.md", "SECURITY.md", "benchmark/README.md"):
    for link in re.findall(r"""(?:\]\(|src="|srcset="|href=")([^)"#]+)""", read(page)):
        if "://" not in link and not os.path.exists(os.path.join(repo, link)):
            errors.append("%s links to a missing file: %s" % (page, link))
print("\n".join(errors) or "Skill format OK")
sys.exit(bool(errors))
