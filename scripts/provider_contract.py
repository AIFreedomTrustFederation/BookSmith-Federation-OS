"""Local provider boundary: unavailable providers never imply successful work."""
from dataclasses import dataclass
import subprocess

@dataclass(frozen=True)
class Result:
    status: str
    detail: str

def invoke(argv, cwd, timeout=60, runner=subprocess.run):
    if not argv or not all(isinstance(arg, str) and arg for arg in argv):
        raise ValueError("explicit argument vector required")
    if timeout <= 0:
        raise ValueError("positive deadline required")
    try:
        result = runner(argv, cwd=cwd, timeout=timeout, check=False,
                        capture_output=True, text=True, shell=False)
    except (FileNotFoundError, PermissionError):
        return Result("unavailable", "provider executable or workspace unavailable")
    except subprocess.TimeoutExpired:
        return Result("timeout", "provider exceeded deadline; inspect before retry")
    if result.returncode != 0:
        return Result("failed", "provider returned nonzero exit status")
    return Result("executed", "process exited successfully; artifact verification required")
