import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml

from .models import EvalTestCase


def _load_yaml(file_path: Path) -> List[Dict[str, Any]]:
    with open(file_path, "r", encoding="utf-8") as f:
        content = yaml.safe_load(f)
    
    if isinstance(content, dict):
        return [content]
    elif isinstance(content, list):
        return content
    else:
        return []


def _load_json(file_path: Path) -> List[Dict[str, Any]]:
    with open(file_path, "r", encoding="utf-8") as f:
        content = json.load(f)
    
    if isinstance(content, dict):
        return [content]
    elif isinstance(content, list):
        return content
    else:
        return []


def load_test_case(file_path: Union[str, Path]) -> Optional[EvalTestCase]:
    file_path = Path(file_path)
    
    if not file_path.exists():
        return None
    
    suffix = file_path.suffix.lower()
    
    try:
        if suffix in (".yaml", ".yml"):
            data_list = _load_yaml(file_path)
        elif suffix == ".json":
            data_list = _load_json(file_path)
        else:
            return None
        
        if data_list:
            return EvalTestCase(**data_list[0])
        return None
    except Exception:
        return None


def load_test_cases(
    directory_or_file: Union[str, Path],
    recursive: bool = True,
) -> List[EvalTestCase]:
    path = Path(directory_or_file)
    
    test_cases: List[EvalTestCase] = []
    
    if path.is_file():
        test_case = load_test_case(path)
        if test_case:
            test_cases.append(test_case)
        return test_cases
    
    if not path.is_dir():
        return test_cases
    
    patterns = ["*.yaml", "*.yml", "*.json"]
    
    for pattern in patterns:
        if recursive:
            file_paths = list(path.rglob(pattern))
        else:
            file_paths = list(path.glob(pattern))
        
        for file_path in file_paths:
            test_case = load_test_case(file_path)
            if test_case:
                test_cases.append(test_case)
    
    seen_ids = set()
    unique_test_cases: List[EvalTestCase] = []
    for tc in test_cases:
        if tc.id not in seen_ids:
            seen_ids.add(tc.id)
            unique_test_cases.append(tc)
    
    return unique_test_cases
