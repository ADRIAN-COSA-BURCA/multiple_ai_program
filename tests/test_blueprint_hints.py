from factory.agents.blueprint import _ANDROID_HINTS, _JAVA_HINTS, _UI_HINTS, _has


def test_word_boundary_hints():
    # 'javascript' should not match _JAVA_HINTS (r'\bjava\b')
    assert not _has("javascript frontend", _JAVA_HINTS)
    assert _has("Java 21 Spring Boot", _JAVA_HINTS)

    # 'android' match
    assert _has("modern android app", _ANDROID_HINTS)
    assert not _has("pandora music app", _ANDROID_HINTS)

    # UI hints
    assert _has("react dashboard", _UI_HINTS)
    assert _has("nextjs application", _UI_HINTS)
