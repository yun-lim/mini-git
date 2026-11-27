"""Mini Git 엔트리 포인트.

실행: python main.py
파이프 입력도 지원한다: python main.py < demo.txt (입력한 명령을 프롬프트와 함께 그대로 보여준다)
"""

import sys

try:
    import readline  # noqa: F401  (터미널에서 방향키/히스토리 편집 지원)
except ImportError:
    readline = None

from minigit.cli import run_repl


def main() -> None:
    """REPL을 시작한다. Ctrl+C로도 깔끔하게 종료한다."""
    try:
        run_repl(sys.stdin, sys.stdout, interactive=sys.stdin.isatty())
    except KeyboardInterrupt:
        print("\nBye.")


if __name__ == "__main__":
    main()
