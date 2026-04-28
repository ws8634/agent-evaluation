import json
import tempfile
from pathlib import Path

import pytest
import yaml

from agent_tool_eval.loader import load_test_case, load_test_cases


class TestLoadTestCase:
    def test_load_yaml_file(self):
        test_data = {
            "id": "TC001",
            "name": "测试用例",
            "input_prompt": "测试提示",
            "expected_tools": ["test_tool"],
        }
        
        with tempfile.NamedTemporaryFile(suffix=".yaml", mode="w", delete=False) as f:
            yaml.dump(test_data, f)
            temp_path = Path(f.name)
        
        try:
            tc = load_test_case(temp_path)
            assert tc is not None
            assert tc.id == "TC001"
            assert tc.name == "测试用例"
            assert tc.input_prompt == "测试提示"
            assert tc.expected_tools == ["test_tool"]
        finally:
            temp_path.unlink()

    def test_load_json_file(self):
        test_data = {
            "id": "TC002",
            "name": "JSON测试",
            "input_prompt": "json prompt",
            "expected_tools": ["json_tool"],
        }
        
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
            json.dump(test_data, f)
            temp_path = Path(f.name)
        
        try:
            tc = load_test_case(temp_path)
            assert tc is not None
            assert tc.id == "TC002"
            assert tc.name == "JSON测试"
        finally:
            temp_path.unlink()

    def test_load_nonexistent_file_returns_none(self):
        tc = load_test_case("/nonexistent/path/test.yaml")
        assert tc is None

    def test_load_invalid_extension_returns_none(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
            f.write("test")
            temp_path = Path(f.name)
        
        try:
            tc = load_test_case(temp_path)
            assert tc is None
        finally:
            temp_path.unlink()


class TestLoadTestCases:
    def test_load_from_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            test_data1 = {
                "id": "TC001",
                "name": "测试1",
                "input_prompt": "prompt1",
                "expected_tools": ["tool1"],
            }
            test_data2 = {
                "id": "TC002",
                "name": "测试2",
                "input_prompt": "prompt2",
                "expected_tools": ["tool2"],
            }
            
            with open(tmpdir_path / "case1.yaml", "w") as f:
                yaml.dump(test_data1, f)
            with open(tmpdir_path / "case2.json", "w") as f:
                json.dump(test_data2, f)
            
            test_cases = load_test_cases(tmpdir_path)
            
            assert len(test_cases) == 2
            ids = {tc.id for tc in test_cases}
            assert "TC001" in ids
            assert "TC002" in ids

    def test_load_from_single_file(self):
        test_data = {
            "id": "TC001",
            "name": "单文件测试",
            "input_prompt": "test",
            "expected_tools": ["tool"],
        }
        
        with tempfile.NamedTemporaryFile(suffix=".yaml", mode="w", delete=False) as f:
            yaml.dump(test_data, f)
            temp_path = Path(f.name)
        
        try:
            test_cases = load_test_cases(temp_path)
            assert len(test_cases) == 1
            assert test_cases[0].id == "TC001"
        finally:
            temp_path.unlink()

    def test_empty_directory_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            test_cases = load_test_cases(tmpdir)
            assert test_cases == []

    def test_duplicate_ids_are_deduplicated(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            test_data = {
                "id": "TC001",
                "name": "测试",
                "input_prompt": "prompt",
                "expected_tools": ["tool"],
            }
            
            with open(tmpdir_path / "case1.yaml", "w") as f:
                yaml.dump(test_data, f)
            with open(tmpdir_path / "case2.yaml", "w") as f:
                yaml.dump(test_data, f)
            
            test_cases = load_test_cases(tmpdir_path)
            assert len(test_cases) == 1
