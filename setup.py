"""Map the two CLI modules to their source-of-truth locations."""

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPy(build_py):
    def find_modules(self):
        return [
            ("", "review_loop", "skills/review-loop/scripts/review_loop.py"),
            ("", "mic_agent_extensions", "installer/python/mic_agent_extensions.py"),
        ]


setup(cmdclass={"build_py": BuildPy})
