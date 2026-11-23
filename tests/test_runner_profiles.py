"""Tests for the TypeScript and Java runner profiles (offline, isolated)."""

import shutil

import pytest

from factory.runner_service import classify_tsc_output, execute_snapshot_tests

needs_tsc = pytest.mark.skipif(not shutil.which("tsc"), reason="tsc is not installed")
needs_javac = pytest.mark.skipif(not shutil.which("javac"), reason="JDK is not installed")
needs_mvn = pytest.mark.skipif(not shutil.which("mvn"), reason="Maven is not installed")

TSCONFIG = '{"compilerOptions": {"strict": true, "noEmit": true, "target": "ES2020"}}'


def test_classify_tsc_output():
    assert classify_tsc_output("") == "clean"
    missing = "a.ts(1,19): error TS2307: Cannot find module 'react'."
    assert classify_tsc_output(missing) == "missing_deps"
    mixed = missing + "\nb.ts(2,1): error TS2322: Type 'string' is not assignable to 'number'."
    assert classify_tsc_output(mixed) == "errors"


@needs_tsc
def test_typescript_pass_fail_and_missing_deps():
    ok = execute_snapshot_tests(
        {"tsconfig.json": TSCONFIG, "src/a.ts": "export const n: number = 1;\n"}
    )
    assert ok.verdict == "passed"
    assert "tsc --noEmit" in ok.command

    bad = execute_snapshot_tests(
        {"tsconfig.json": TSCONFIG, "src/a.ts": "export const n: number = 'x';\n"}
    )
    assert bad.verdict == "failed"
    assert "TS2322" in (bad.stdout + bad.stderr)

    # Missing third-party types are NOT a failure: the check is reported as not run.
    react_src = "import React from 'react';\nexport default React;\n"
    deps = execute_snapshot_tests({"tsconfig.json": TSCONFIG, "src/a.ts": react_src})
    assert deps.verdict == "not_run"
    assert "node_modules" in (deps.not_run_reason or "")


@needs_javac
def test_java_javac_compile_check_pass_and_fail():
    ok = execute_snapshot_tests(
        {"src/Hello.java": "public class Hello { public static void main(String[] a) {} }\n"}
    )
    assert ok.verdict == "passed"
    assert ok.command == "javac"

    bad = execute_snapshot_tests({"src/Bad.java": "public class Bad { int x = ; }\n"})
    assert bad.verdict == "failed"


@needs_mvn
@needs_javac
def test_maven_offline_junit_pass_and_fail():
    pom = (
        '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
        "<groupId>t</groupId><artifactId>t</artifactId><version>1</version>"
        "<properties><maven.compiler.release>17</maven.compiler.release>"
        "<project.build.sourceEncoding>UTF-8</project.build.sourceEncoding></properties>"
        "<dependencies><dependency><groupId>org.junit.jupiter</groupId>"
        "<artifactId>junit-jupiter</artifactId><version>5.10.2</version>"
        "<scope>test</scope></dependency></dependencies>"
        "<build><plugins><plugin><groupId>org.apache.maven.plugins</groupId>"
        "<artifactId>maven-surefire-plugin</artifactId><version>3.2.5</version>"
        "</plugin></plugins></build></project>"
    )
    good_test = (
        "import org.junit.jupiter.api.Test;\n"
        "import static org.junit.jupiter.api.Assertions.assertEquals;\n"
        "class CalcTest { @Test void adds() { assertEquals(4, 2 + 2); } }\n"
    )
    ok = execute_snapshot_tests(
        {"pom.xml": pom, "src/test/java/CalcTest.java": good_test}, timeout_seconds=120
    )
    assert ok.verdict == "passed", ok.stdout + ok.stderr
    assert "mvn test" in ok.command

    bad_test = good_test.replace("assertEquals(4, 2 + 2)", "assertEquals(5, 2 + 2)")
    bad = execute_snapshot_tests(
        {"pom.xml": pom, "src/test/java/CalcTest.java": bad_test}, timeout_seconds=120
    )
    assert bad.verdict == "failed"


@needs_javac
def test_maven_uncached_dependency_and_gradle_report_not_run():
    pom = (
        '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>'
        "<groupId>t</groupId><artifactId>t</artifactId><version>1</version>"
        "<dependencies><dependency><groupId>org.springframework.boot</groupId>"
        "<artifactId>spring-boot-starter-web</artifactId><version>3.3.0</version>"
        "</dependency></dependencies></project>"
    )
    if shutil.which("mvn"):
        res = execute_snapshot_tests({"pom.xml": pom}, timeout_seconds=120)
        assert res.verdict == "not_run"
        assert "offline cache" in (res.not_run_reason or "")

    gradle = execute_snapshot_tests({"build.gradle": "plugins { id 'java' }\n"})
    assert gradle.verdict == "not_run"
    assert "Gradle" in (gradle.not_run_reason or "")
