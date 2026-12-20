"""Google Cloud translation with a per-client language cache."""

from google.cloud import translate_v3 as translate


class Translator:
    def __init__(self, project_id: str):
        self.parent = f"projects/{project_id}/locations/global"
        self.client = translate.TranslationServiceAsyncClient()
        self.languages = None

    async def translate_text(self, text: str, target_language: str):
        response = await self.client.translate_text(
            contents=[text],
            parent=self.parent,
            mime_type="text/plain",
            target_language_code=target_language,
        )
        if not response.translations:
            raise ValueError("Google Cloud returned no translations.")
        return response.translations[0]

    async def get_supported_languages(self) -> dict[str, str]:
        if self.languages is None:
            response = await self.client.get_supported_languages(
                parent=self.parent, display_language_code="en"
            )
            self.languages = {
                language.language_code.lower(): language.display_name
                for language in response.languages
                if language.support_target
            }
        return self.languages
