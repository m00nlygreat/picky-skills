"""Check a standalone SVG against the svg4ppt authoring rules."""

import argparse
from pathlib import Path
import re
import sys
from xml.etree import ElementTree


SVG = "{http://www.w3.org/2000/svg}"
SLOTS = (
    "dark-1", "dark-2", "light-1", "light-2", "hyperlink", "followed-hyperlink",
    *(f"accent-{index}" for index in range(1, 7)), "font-body",
)
PREFIX = "svg4ppt-fallback-"
COMMENT = re.compile(r"/\*.*?\*/", re.S)


def inspect(path):
    source = path.read_text(encoding="utf-8-sig")
    if re.search(r"<!DOCTYPE\b", source, re.I):
        return ["DOCTYPE is unsupported."]
    root = ElementTree.fromstring(source)
    if root.tag != SVG + "svg":
        return ["Expected an SVG root with the SVG namespace."]
    styles = [COMMENT.sub("", element.text or "") for element in root.iter(SVG + "style")]
    if not styles:
        return ["An internal style element is required."]
    errors = []
    css = "\n".join(styles)
    declarations = []
    references = [css]
    for element in root.iter():
        name = element.tag.removeprefix(SVG)
        if not element.tag.startswith(SVG) or name in {
            "script", "foreignObject", "animate", "animateMotion", "animateTransform", "set", "discard",
        }:
            errors.append(f"Unsupported SVG element: {name}")
        for attr, value in element.attrib.items():
            local = attr.rsplit("}", 1)[-1].lower()
            if local.startswith("on") or (local == "href" and not value.startswith("#")):
                errors.append(f"Unsupported SVG attribute: {local}")
            if local == "style":
                declarations.append(value)
            references.append(value)

    root_rules = re.findall(r"(?:^|})\s*svg\s*\{([^{}]*)\}", css)
    for slot in SLOTS:
        fallback = re.escape("--" + PREFIX + slot)
        values = [
            value.strip() for rule in root_rules
            for value in re.findall(rf"{fallback}\s*:\s*([^;]+)", rule)
        ]
        if len(values) != 1 or not values[0] or (
            slot != "font-body" and not re.fullmatch(r"#[\da-fA-F]{6}", values[0])
        ):
            errors.append(f"Expected one default for --{PREFIX}{slot} in the svg rule.")
        public = re.escape("--" + slot)
        if re.search(rf"(?<![\w-]){public}\s*:", "\n".join([css, *declarations])):
            errors.append(f"Do not declare --{slot} inside the SVG.")
        expected = re.compile(rf"var\(\s*{public}\s*,\s*var\(\s*{fallback}\s*\)\s*\)")
        if slot == "font-body" and not any(
            re.search(r"font-family\s*:\s*" + expected.pattern, rule) for rule in root_rules
        ):
            errors.append("Set the svg font-family using --font-body and its default.")
        for value in references:
            if re.search(rf"var\(\s*{public}(?![\w-])", expected.sub("", value)):
                errors.append(f"Reference --{slot} with its corresponding fallback.")
                break

    for value in references:
        if re.search(r"@import\b", value, re.I) or any(
            not match.strip().strip("\"'").startswith("#")
            for match in re.findall(r"url\(([^)]*)\)", value, re.I)
        ):
            errors.append("Use internal SVG references only.")
            break
    return list(dict.fromkeys(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    args = parser.parse_args()
    try:
        errors = inspect(args.svg)
    except (OSError, UnicodeError, ElementTree.ParseError) as error:
        errors = [str(error)]
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
