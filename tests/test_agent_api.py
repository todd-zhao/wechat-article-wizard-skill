#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号写作助手 - Agent API 测试框架
模拟 Agent 调用 Skill，测试边界条件、安全性和异常处理
"""

import os
import sys
import json
import tempfile
import shutil
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum

# 添加项目路径
current_dir = Path(__file__).parent
project_dir = current_dir.parent
sys.path.insert(0, str(project_dir))
sys.path.insert(0, str(project_dir / "src"))

from src.api_wrapper import WeChatArticleAPI, APIResponse


class TestStatus(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"
    ERROR = "ERROR"


@dataclass
class TestCase:
    name: str
    description: str
    category: str
    api_method: str
    api_args: Dict[str, Any]
    expected_success: bool
    expected_error_code: Optional[str] = None
    expected_keywords: List[str] = field(default_factory=list)


@dataclass
class TestResult:
    test_case: TestCase
    status: TestStatus
    actual_success: bool = False
    actual_error_code: Optional[str] = None
    actual_message: str = ""
    error_detail: str = ""
    duration: float = 0.0


class TestReporter:
    def __init__(self):
        self.results: List[TestResult] = []

    def add_result(self, result: TestResult):
        self.results.append(result)

    def generate_report(self) -> str:
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == TestStatus.PASS)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAIL)
        errors = sum(1 for r in self.results if r.status == TestStatus.ERROR)
        skipped = sum(1 for r in self.results if r.status == TestStatus.SKIP)

        report = []
        report.append("=" * 70)
        report.append("Agent API Test Report")
        report.append("=" * 70)
        report.append(f"Total: {total} tests")
        report.append(f"Passed: {passed}")
        report.append(f"Failed: {failed}")
        report.append(f"Errors: {errors}")
        report.append(f"Skipped: {skipped}")
        report.append(f"Pass Rate: {passed/total*100:.1f}%" if total > 0 else "Pass Rate: N/A")
        report.append("")

        categories = {}
        for r in self.results:
            cat = r.test_case.category
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(r)

        category_names = {
            "normal": "Normal Tests",
            "boundary": "Boundary Tests",
            "security": "Security Tests",
            "exception": "Exception Tests"
        }

        for cat, name in category_names.items():
            if cat in categories:
                report.append(f"[{name}]")
                report.append("-" * 70)
                for r in categories[cat]:
                    icon = "[OK]" if r.status == TestStatus.PASS else "[FAIL]" if r.status == TestStatus.FAIL else "[ERR]" if r.status == TestStatus.ERROR else "[SKIP]"
                    report.append(f"  {icon} {r.test_case.name}")
                    if r.status != TestStatus.PASS and r.error_detail:
                        report.append(f"      Error: {r.error_detail[:100]}")
                report.append("")

        report.append("=" * 70)
        return "\n".join(report)

    def generate_json_report(self) -> str:
        data = {
            "summary": {
                "total": len(self.results),
                "passed": sum(1 for r in self.results if r.status == TestStatus.PASS),
                "failed": sum(1 for r in self.results if r.status == TestStatus.FAIL),
                "errors": sum(1 for r in self.results if r.status == TestStatus.ERROR),
                "skipped": sum(1 for r in self.results if r.status == TestStatus.SKIP)
            },
            "results": []
        }
        for r in self.results:
            data["results"].append({
                "name": r.test_case.name,
                "category": r.test_case.category,
                "status": r.status.value,
                "expected_success": r.test_case.expected_success,
                "actual_success": r.actual_success,
                "error_detail": r.error_detail
            })
        return json.dumps(data, ensure_ascii=False, indent=2)


class AgentAPITestSuite:
    def __init__(self, test_env: bool = True):
        self.test_env = test_env
        self.reporter = TestReporter()
        self.api = None
        self.temp_dir = None

    def setup(self):
        if self.test_env:
            self.temp_dir = tempfile.mkdtemp(prefix="wechat_test_")
            print(f"[SETUP] Temp dir: {self.temp_dir}")

    def teardown(self):
        if self.api:
            self.api.close()
        if self.test_env and self.temp_dir:
            print(f"[TEARDOWN] Cleanup: {self.temp_dir}")
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def run_test(self, test_case: TestCase) -> TestResult:
        start_time = time.time()
        result = TestResult(test_case=test_case, status=TestStatus.FAIL)

        try:
            if self.api is None:
                self.api = WeChatArticleAPI(quiet=True)

            method = getattr(self.api, test_case.api_method, None)
            if not method:
                result.status = TestStatus.ERROR
                result.error_detail = f"Method not found: {test_case.api_method}"
                return result

            response = method(**test_case.api_args)
            result.actual_success = response.success
            result.actual_error_code = response.error_code
            result.actual_message = response.message

            if response.success != test_case.expected_success:
                result.error_detail = f"Expected success={test_case.expected_success}, got {response.success}"
                return result

            if test_case.expected_error_code and response.error_code != test_case.expected_error_code:
                result.error_detail = f"Expected error {test_case.expected_error_code}, got {response.error_code}"
                return result

            for keyword in test_case.expected_keywords:
                if keyword not in response.message:
                    result.error_detail = f"Keyword not found: {keyword}"
                    return result

            result.status = TestStatus.PASS

        except Exception as e:
            result.status = TestStatus.ERROR
            result.error_detail = str(e)
        finally:
            result.duration = time.time() - start_time
        return result

    def get_normal_tests(self) -> List[TestCase]:
        return [
            TestCase("check_config", "Check config status", "normal", "check_config", {}, True, expected_keywords=["配置"]),
            TestCase("list_styles", "List all styles", "normal", "list_styles", {}, True, expected_keywords=["风格"]),
            TestCase("get_style", "Get current style", "normal", "get_style", {}, True),
            TestCase("set_style", "Set default style", "normal", "set_style", {"style": "default"}, True),
            TestCase("list_topics", "List topics", "normal", "list_topics", {}, True),
            TestCase("get_pending_count", "Get pending count", "normal", "get_pending_count", {}, True),
        ]

    def get_boundary_tests(self) -> List[TestCase]:
        return [
            TestCase("write_empty_topic", "Write with empty topic", "boundary", "write_article", {"topic": ""}, False),
            TestCase("write_long_topic", "Write with long topic (500 chars)", "boundary", "write_article", {"topic": "A" * 500}, False),
            TestCase("write_special_chars", "Write with special chars", "boundary", "write_article", {"topic": "<script>alert('xss')</script>"}, False),
            TestCase("set_invalid_style", "Set invalid style", "boundary", "set_style", {"style": "invalid"}, False),
            TestCase("set_empty_style", "Set empty style", "boundary", "set_style", {"style": ""}, False),
            TestCase("add_empty_topic", "Add empty topic", "boundary", "add_topic", {"topic": ""}, False),
            TestCase("add_long_topic", "Add long topic (500 chars)", "boundary", "add_topic", {"topic": "B" * 500}, False),
            TestCase("delete_nonexistent", "Delete nonexistent topic", "boundary", "delete_topic", {"topic_id": 999999}, True),
            TestCase("add_invalid_date", "Add topic with invalid date", "boundary", "add_topic", {"topic": "Test", "target_date": "invalid"}, False),
        ]

    def get_security_tests(self) -> List[TestCase]:
        return [
            TestCase("sql_injection_name", "SQL injection in topic name", "security", "add_topic", {"topic": "'; DROP TABLE article_plans; --"}, False),
            TestCase("sql_injection_date", "SQL injection in date", "security", "add_topic", {"topic": "Test", "target_date": "2026-01-01'; DROP TABLE article_plans; --"}, False),
            TestCase("xss_attack", "XSS attack in topic", "security", "add_topic", {"topic": "<script>alert(document.cookie)</script>"}, False),
            TestCase("path_traversal", "Path traversal attack", "security", "write_article", {"topic": "../../../etc/passwd"}, False),
            TestCase("command_injection", "Command injection", "security", "add_topic", {"topic": "test; rm -rf /"}, False),
            TestCase("fake_credentials", "Fake credentials", "security", "setup_credentials", {"appid": "fake", "secret": "fake", "api_key": "fake"}, False),
            TestCase("empty_credentials", "Empty credentials", "security", "setup_credentials", {"appid": "", "secret": "", "api_key": ""}, False),
            TestCase("oversized_credentials", "Oversized credentials", "security", "setup_credentials", {"appid": "A"*1000, "secret": "B"*1000, "api_key": "C"*1000}, False),
            TestCase("malicious_content", "Malicious content", "security", "write_article", {"topic": "Test", "content": "<script>evil()</script>"}, False),
            TestCase("malicious_file", "Read from malicious path", "security", "write_article", {"topic": "Test", "from_file": "../../../etc/passwd"}, False),
        ]

    def get_exception_tests(self) -> List[TestCase]:
        return [
            TestCase("write_none_topic", "Write with None topic", "exception", "write_article", {"topic": None}, False),
            TestCase("add_none_topic", "Add None topic", "exception", "add_topic", {"topic": None}, False),
            TestCase("set_none_style", "Set None style", "exception", "set_style", {"style": None}, False),
            TestCase("delete_invalid_id", "Delete with invalid ID type", "exception", "delete_topic", {"topic_id": "invalid"}, False),
            TestCase("delete_negative_id", "Delete with negative ID", "exception", "delete_topic", {"topic_id": -1}, False),
            TestCase("delete_zero_id", "Delete with zero ID", "exception", "delete_topic", {"topic_id": 0}, False),
            TestCase("list_invalid_status", "List with invalid status", "exception", "list_topics", {"status": "invalid"}, True),
            TestCase("write_conflict_args", "Write with conflicting args", "exception", "write_article", {"topic": "Test", "content": "x", "from_file": "f.txt"}, False),
            TestCase("write_nonexistent_file", "Write from nonexistent file", "exception", "write_article", {"topic": "Test", "from_file": "nonexistent_12345.txt"}, False),
        ]

    def run_all_tests(self) -> TestReporter:
        self.setup()
        try:
            all_tests = []
            all_tests.extend(self.get_normal_tests())
            all_tests.extend(self.get_boundary_tests())
            all_tests.extend(self.get_security_tests())
            all_tests.extend(self.get_exception_tests())

            print(f"\nRunning {len(all_tests)} tests...\n")

            for i, test_case in enumerate(all_tests, 1):
                print(f"[{i}/{len(all_tests)}] Running: {test_case.name}")
                result = self.run_test(test_case)
                self.reporter.add_result(result)
                icon = "[OK]" if result.status == TestStatus.PASS else "[FAIL]" if result.status == TestStatus.FAIL else "[ERR]" if result.status == TestStatus.ERROR else "[SKIP]"
                print(f"  {icon} {result.status.value}")
                if result.status != TestStatus.PASS and result.error_detail:
                    print(f"      Error: {result.error_detail[:80]}")

            print("\n" + self.reporter.generate_report())
        finally:
            self.teardown()
        return self.reporter


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Agent API Test Framework")
    parser.add_argument("--output", "-o", help="Output report file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--category", "-c", choices=["normal", "boundary", "security", "exception"])
    parser.add_argument("--real-env", action="store_true", help="Run in real environment")
    args = parser.parse_args()

    suite = AgentAPITestSuite(test_env=not args.real_env)
    reporter = suite.run_all_tests()

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            if args.json:
                f.write(reporter.generate_json_report())
            else:
                f.write(reporter.generate_report())
        print(f"\nReport saved to: {args.output}")

    failed = sum(1 for r in reporter.results if r.status == TestStatus.FAIL)
    errors = sum(1 for r in reporter.results if r.status == TestStatus.ERROR)
    sys.exit(0 if (failed + errors) == 0 else 1)


if __name__ == "__main__":
    main()
