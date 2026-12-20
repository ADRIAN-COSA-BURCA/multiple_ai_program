FROM docker:27-cli AS docker-cli

FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.4 /uv /uvx /bin/
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker-cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# git + multi-language toolchains (Node/npm + TypeScript, PHP lint, JDK + Maven for Java)
RUN apt-get update \
    && apt-get install -y --no-install-recommends git nodejs npm php-cli default-jdk-headless maven \
    && npm install -g typescript@5 \
    && rm -rf /var/lib/apt/lists/*

# Pre-warm an offline Maven repository (JUnit 5 + surefire) at build time, because the
# isolated test runner has no network access. Projects needing other dependencies report NOT RUN.
ENV MAVEN_OFFLINE_REPO=/opt/m2-cache
RUN mkdir -p /tmp/warm/src/test/java /tmp/warm/src/main/java \
    && printf '%s\n' \
      '<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>' \
      '<groupId>warm</groupId><artifactId>warm</artifactId><version>1</version>' \
      '<properties><maven.compiler.release>17</maven.compiler.release>' \
      '<project.build.sourceEncoding>UTF-8</project.build.sourceEncoding></properties>' \
      '<dependencies><dependency><groupId>org.junit.jupiter</groupId>' \
      '<artifactId>junit-jupiter</artifactId><version>5.10.2</version><scope>test</scope>' \
      '</dependency></dependencies>' \
      '<build><plugins><plugin><groupId>org.apache.maven.plugins</groupId>' \
      '<artifactId>maven-surefire-plugin</artifactId><version>3.2.5</version>' \
      '</plugin></plugins></build></project>' > /tmp/warm/pom.xml \
    && printf '%s\n' 'public class WarmTest { @org.junit.jupiter.api.Test void ok() {} }' \
      > /tmp/warm/src/test/java/WarmTest.java \
    && cd /tmp/warm && mvn -q -B -Dmaven.repo.local=/opt/m2-cache test \
    && chmod -R a+rX /opt/m2-cache && rm -rf /tmp/warm

WORKDIR /app

# Dependencies first (cached layer)
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project

# Project source
COPY . .
RUN uv sync --frozen \
    && uv pip install --python /opt/venv/bin/python --no-cache numpy pandas

EXPOSE 8000
CMD ["uvicorn", "factory.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "src"]
