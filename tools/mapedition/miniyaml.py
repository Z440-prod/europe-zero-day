"""Just enough MiniYaml to filter rule files: a tree of (key, value, children)."""
import re


class Node:
    def __init__(self, key, value="", children=None):
        self.key, self.value, self.children = key, value, children if children is not None else []

    def get(self, key):
        return next((c for c in self.children if c.key == key), None)

    def walk(self):
        for c in self.children:
            yield c
            yield from c.walk()


def parse(text):
    root = Node("")
    stack = [(-1, root)]
    for line in text.splitlines():
        line = re.sub(r"(^|\s)#.*$", "", line).rstrip()
        if not line.strip():
            continue
        depth = len(line) - len(line.lstrip("\t"))
        key, _, value = line.strip().partition(":")
        node = Node(key, value.strip())
        while stack[-1][0] >= depth:
            stack.pop()
        stack[-1][1].children.append(node)
        stack.append((depth, node))
    return root


def dump(root):
    lines = []

    def emit(node, depth):
        lines.append("\t" * depth + node.key + ":" + (" " + node.value if node.value else ""))
        for c in node.children:
            emit(c, depth + 1)

    for top in root.children:
        emit(top, 0)
        lines.append("")
    return "\n".join(lines)
