import re

# name, optional [extras], then the rest of the line (version specifiers)
_LINE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(.*)$")
# exact pin "==1.2.3" (but not "===", "<=", ">=", "~=", "!=")
_PIN = re.compile(r"(?<![=!<>~])==(?!=)\s*([^\s,;]+)")


def parse_requirements(text):
    """Parse the text of a requirements.txt file.

    Returns (dependencies, skipped):
      dependencies: [{"name": ..., "version": ...}] for exactly pinned packages
      skipped:      [{"line": ..., "reason": ...}] for lines that can't be checked
    """
    dependencies, skipped, seen = [], [], set()

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()      # drop comments
        if not line:
            continue
        if line.startswith("-"):                  # -r other.txt, -e ., --index-url ...
            skipped.append({"line": line, "reason": "pip option, not a package"})
            continue
        line = line.split(";", 1)[0].strip()      # drop environment markers

        match = _LINE.match(line)
        if not match:
            skipped.append({"line": line, "reason": "could not understand this line"})
            continue

        name, spec = match.group(1), match.group(2)
        pin = _PIN.search(spec)
        if not pin or "*" in pin.group(1):
            reason = "version not pinned with ==" if spec else "no version given"
            skipped.append({"line": line, "reason": reason})
            continue

        key = (name.lower(), pin.group(1))
        if key not in seen:
            seen.add(key)
            dependencies.append({"name": name, "version": pin.group(1)})

    return dependencies, skipped
