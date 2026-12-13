"""Validate the level and sync RARS machine code to two Logisim ROMs."""
import argparse
from collections import deque
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "software/game.asm"
HEX = ROOT / "software/game.hex"
LEVEL = ROOT / "levels/01.txt"
CIRCUIT = ROOT / "hardware/mini-sokoban.circ"
TILES = "_#.$@"


def read_level():
    rows = LEVEL.read_text(encoding="utf-8-sig").splitlines()
    if len(rows) != 8 or any(len(row) != 8 for row in rows):
        raise ValueError("地图必须是 8 行，每行 8 个字符")
    board = "".join(rows)
    if set(board) - set(TILES) or any(board.count(ch) != 1 for ch in "@$."):
        raise ValueError("只支持 _ # . $ @，玩家、箱子、目标必须各有一个")
    if any(ch != "#" for i, ch in enumerate(board)
           if i % 8 in (0, 7) or i // 8 in (0, 7)):
        raise ValueError("地图四周必须封墙")
    return board


def shortest_path(board):
    start = (board.index("@"), board.index("$"))
    goal = board.index(".")
    queue = deque([(start, "")])
    seen = {start}
    while queue:
        (player, box), path = queue.popleft()
        if box == goal:
            return path
        for key, delta in zip("UDLR", (-8, 8, -1, 1)):
            p = player + delta
            b = box + delta if p == box else box
            if board[p] == "#" or board[b] == "#" or (p, b) in seen:
                continue
            seen.add((p, b))
            queue.append(((p, b), path + key))
    raise ValueError("当前关卡无解，未写入电路")


def assemble(jar):
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "program.txt"
        subprocess.run([
            "java", "-Dfile.encoding=UTF-8", "-jar", str(jar), "nc", "a", "ae2",
            "mc", "CompactTextAtZero", "dump", ".text", "HexText", str(output), str(ASM)
        ], check=True)
        return [int(w, 16) for w in output.read_text(encoding="ascii").split()]


def check_instructions(words):
    # opcode + funct3 (+ funct7 for ADD). All other encodings are unsupported.
    if not 0 < len(words) <= 1024:
        raise ValueError("程序 ROM 容量为 1024 个指令字")
    for i, word in enumerate(words):
        if 0 <= word < 2**32 and (
            word & 0x707f in {0x13, 0x2003, 0x2023, 0x63, 0x1063}
            or word & 0xfe00707f == 0x33
        ):
            continue
        raise ValueError(f"PC=0x{i*4:04x} 出现核心不支持的指令 0x{word:08x}")


def lines(words, width):
    formatted = [f"{word:0{width}x}" for word in words]
    return "".join(" ".join(formatted[i:i + 8]) + "\n" for i in range(0, len(words), 8))


def render_roms(xml, images):
    # Preserve all hand edits and Logisim's serialization outside 'contents'.
    seen = set()

    def replace(match):
        fragment = match.group(0)
        rom = ET.fromstring(fragment)
        attrs = {a.get("name"): a.get("val") for a in rom.findall("a")}
        label = attrs.get("label")
        if label not in images:
            return fragment
        a, d, payload = images[label]
        if (label in seen or attrs.get("addrWidth") != str(a)
                or attrs.get("dataWidth") != str(d)):
            raise ValueError(f"ROM {label} 标签重复或位宽不符")
        seen.add(label)
        content = f'addr/data: {a} {d}\n{payload}'
        sub, count = re.subn(r'(<a\s+name="contents"\s*>).*?(</a>)',
                             lambda m: m[1] + content + m[2], fragment, flags=re.S)
        if count != 1:
            raise ValueError(f"ROM {label} 无法定位 contents")
        return sub

    xml = re.sub(r'<comp\b[^>]*\bname="ROM"[^>]*>.*?</comp>', replace, xml, flags=re.S)
    if seen != set(images):
        raise ValueError("请检查 GAME 和 LEVEL 两块 ROM 的标签")
    ET.fromstring(xml)
    return xml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rars", type=Path, help="使用指定的 RARS jar 重新汇编 game.asm")
    parser.add_argument("--write", action="store_true", help="写回 HEX 和内嵌 ROM，默认仅检查")
    args = parser.parse_args()
    board = read_level()
    route = shortest_path(board)
    if args.rars:
        code = assemble(args.rars)
    else:
        content = HEX.read_text(encoding="ascii").split()
        if content[:2] != ["v2.0", "raw"]:
            raise ValueError("需要 Logisim v2.0 raw 格式的 game.hex")
        code = [int(w, 16) for w in content[2:]]
    check_instructions(code)
    program = lines(code, 8)
    level = lines([TILES.index(ch) for ch in board], 1)
    xml = render_roms(CIRCUIT.read_text(encoding="utf-8"), {
        "GAME": (10, 32, program), "LEVEL": (6, 3, level)
    })
    targets = {HEX: "v2.0 raw\n" + program, LEVEL.with_suffix(".hex"): "v2.0 raw\n" + level,
               CIRCUIT: xml}
    dirty = [p for p, text in targets.items() if not p.exists() or
             p.read_text(encoding="utf-8") != text]
    if dirty and not args.write:
        raise ValueError("文件未同步，请加 --write 重新生成 " + ", ".join(p.name for p in dirty))
    for path in dirty:
        path.write_bytes(targets[path].encode("utf-8"))
        print(f"更新 {path.relative_to(ROOT)}")
    source = "RARS 重汇编" if args.rars else "复用 game.hex"
    print(f"通过（{source}） · {len(code)} 条指令 · 最短解 {len(route)} 步 {route}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as err:
        raise SystemExit(str(err)) from err
