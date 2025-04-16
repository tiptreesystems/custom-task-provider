import os

from tasx.provider import ProviderApp, ServiceApp, TaskApp, call, ProviderAppSettings


provider = ProviderApp(
    settings=ProviderAppSettings(
        search_model_name="gpt-4o-mini",
        authorization=os.environ.get("TASX_PROVIDER_SECRET"),
    ),
    base_url=os.environ.get("TASX_PROVIDER_BASE_URL", "localhost:4910"),
    name="personal",
)


class PersonalNotes(ServiceApp):
    """
    Service providing access to personal notes.
    """

    pass


personal_notes = PersonalNotes(categories=["notes", "personal"], provider=provider)


@personal_notes.task
class SearchNotes(TaskApp):
    """
    Search for notes.
    """

    @call
    async def entry(self, query: str) -> dict:
        """
        Args:
            query: The query to search for in the notes.
        """
        return {"results": []}


provider_app = provider.build_app(
    include_root_endpoint=True, include_registry_endpoints=True
)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(provider_app, host="localhost", port=4910)
