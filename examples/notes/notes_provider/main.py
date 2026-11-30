"""Serves the provider: `python -m notes_provider.main`, or the `ProviderApp` version with `... main provider-app`."""

import sys

from notes_provider.config import Settings
from notes_provider.provider import build_provider
from notes_provider.provider_app import build_provider_app


def main() -> None:
    arguments = sys.argv[1:]
    if arguments not in ([], ["provider-app"]):
        sys.exit("usage: python -m notes_provider.main [provider-app]")
    settings = Settings()
    if arguments == ["provider-app"]:
        # ProviderApp serves the root and registry routes only when asked; Provider always does.
        build_provider_app(settings).serve_app(
            host=settings.host,
            port=settings.port,
            include_root_endpoint=True,
            include_registry_endpoints=True,
        )
    else:
        build_provider(settings).run(host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
