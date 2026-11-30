"""A minimal task provider with one task. Run it with `python provider.py`.

It reads its public URL and API key from `TASX_PROVIDER_BASE_URL` and
`TASX_PROVIDER_API_KEY`, and refuses to start without them. Every request except
`/health` and the API docs must carry the key as `Authorization: Bearer <key>`,
as Althea's do.
"""

from tasx.provider import Provider

provider = Provider(
    # The name you enter in Althea, exactly.
    "hello",
    # Althea shows this to its agent, so say what the provider's tasks are for.
    description="Greets people by name.",
)


@provider.task
async def say_hello(name: str) -> dict:
    """Say hello to someone by name.

    Args:
        name: The person to greet.
    """
    return {"greeting": f"Hello, {name}!"}


if __name__ == "__main__":
    provider.run(host="127.0.0.1", port=4910)
