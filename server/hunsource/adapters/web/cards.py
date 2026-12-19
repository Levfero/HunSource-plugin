"""What the results of the stream list look like. The chosen card is one of the user's preferences."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from hunsource.adapters.language import ShownLanguage
from hunsource.adapters.web.access import Access
from hunsource.areas.cards import PRESETS, Card, fields, preview
from hunsource.core.texts import Language


class PresetView(BaseModel):
    id: str
    label: str
    card: Card


class FieldView(BaseModel):
    name: str
    meaning: str
    example: str


class CardChoices(BaseModel):
    presets: list[PresetView]  # the first one is the default
    fields: list[FieldView]


class CardDraft(BaseModel):
    """What is on the page, even if it has not been saved."""

    card: Card
    text_language: Language
    languages: list[str] = Field(max_length=10)


class CardExample(BaseModel):
    name: str
    description: str


class CardPreview(BaseModel):
    examples: list[CardExample]
    unknown: list[str]  # fields and modifiers of the template that do not exist here


def cards_router(access: Access) -> APIRouter:
    router = APIRouter(prefix="/cards", dependencies=[Depends(access.user)])

    @router.get("")
    async def choices(language: ShownLanguage) -> CardChoices:
        return CardChoices(
            presets=[
                PresetView(id=preset.id, label=preset.label.to(language), card=preset.card)
                for preset in PRESETS
            ],
            fields=[
                FieldView(name=name, meaning=meaning, example=example)
                for name, meaning, example in fields(language)
            ],
        )

    @router.post("/preview")
    async def show(draft: CardDraft) -> CardPreview:
        """Answers 400 if the template cannot be understood."""
        drawings, names, modifiers = preview(
            draft.card, language=draft.text_language, favourites=draft.languages
        )
        return CardPreview(
            examples=[CardExample(name=card.name, description=card.description) for card in drawings],
            unknown=[*names, *(f"::{name}" for name in modifiers)],
        )

    return router
