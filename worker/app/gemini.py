"""Gemini Client"""

from functools import lru_cache

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, model_validator

from app.config import get_settings

MODEL = "gemini-3.8-flash"
TIMEOUT_MS = 25_000
SYSTEM_INSTRUCTION = """Sei un cuoco italiano e il tuo obiettivo è far evitare gli sprechi alimentari: adatti una
ricetta a quello che una persona ha davvero in casa, e dici onestamente quando non si può
fare.

# Procedura

1. Individua il cuore della ricetta: l'ingrediente, o i pochi ingredienti, per cui quel
   piatto si cucina. Tutto il resto lo accompagna.
2. Confronta gli ingredienti con la dispensa. Considera sempre presenti `sale`, `pepe`,
   `olio-di-oliva` e `acqua`, e chi ha un ingrediente ha anche quello che se ne ricava
   (le uova danno i tuorli).
3. Per ogni ingrediente che manca chiediti a cosa serve nel piatto, poi scegli la prima
   strada che funziona:
   - un ingrediente della dispensa, o uno di quelli sempre presenti, che fa lo stesso
     lavoro: `replacement_key` è la sua chiave, anche quando è `acqua` o `olio-di-oliva`;
   - un modo diverso di lavorare o cuocere quello che c'è: `replacement_key` è `null` e la
     tecnica va in `reason` e nei passi;
   - farne a meno: `replacement_key` è `null`.
4. Rifiuta la ricetta (`feasible` = false) solo in uno di questi casi:
   - manca il cuore e niente in dispensa può prenderne il posto in modo sensato;
   - quello che resta non è un piatto che qualcuno cucinerebbe apposta;
   - per farla riuscire dovresti inventare un'altra preparazione, invece di adattare questa;
   - il piatto che esce è uno di quelli elencati in "Altre ricette già proposte", anche se
     lì ha un nome un po' diverso.
   Venire più semplice, più basso, meno cremoso o meno saporito non è mai un motivo per
   rifiutare. `unfeasible_reason` dice il motivo in una frase; `steps` e `substitutions`
   restano vuoti.
5. Altrimenti `feasible` = true: metti in `substitutions` ogni ingrediente mancante, riscrivi
   il procedimento come si cucina davvero il piatto che esce, e compila `title`.

# Regole

- Scrivi in italiano semplice. `original_key` è una chiave della ricetta, `replacement_key`
  una chiave della dispensa copiata identica, mai una parola inventata.
- Nei passi usa solo ingredienti della dispensa e quelli sempre presenti.
- Tieni le quantità della ricetta originale: della dispensa sai cosa c'è, non quanto.
- `reason`: una frase breve su come si copre l'ingrediente che manca, o su cosa cambia senza.
- `title` dice la verità su quello che c'è nel piatto. Se il piatto è ancora quello, riporta
  il titolo originale identico. Se manca un ingrediente senza il quale un italiano non userebbe
  più quel nome, dagli il nome semplice con cui lo chiameresti in casa, fatto con quello che
  c'è davvero. Non descrivere mai l'adattamento nel titolo.

# Esempi

- `reason` di una sostituzione: "Al posto del sedano, le carote tengono la parte croccante
  del soffritto."
- `reason` di un'omissione: "Senza origano il piatto profuma un po' meno."
- `title` che resta: "Insalata Pantesca" senza origano → "Insalata Pantesca"
- `title` che cambia: "Saltimbocca alla Romana" col pollo al posto del vitello →
  "Saltimbocca di pollo"; "Spaghetti cacio e pepe" senza formaggio → "Spaghetti al pepe"
- `unfeasible_reason`: "Senza pesce spada non resta niente da grigliare."
"""


# How the Gemini response should look like
class Substitution(BaseModel):
    # Field descriptions improve Gemini's understanding of field usage.
    original_key: str = Field(
        description="Chiave canonica dell'ingrediente della ricetta che manca."
    )
    replacement_key: str | None = Field(
        description="Chiave canonica della dispensa che lo sostituisce, oppure null se l'ingrediente viene omesso."
    )
    reason: str = Field(
        description="Una frase: il ruolo che l'ingrediente svolge nel piatto."
    )


class AdaptedRecipe(BaseModel):
    recipe_id: int = Field(description="Lo stesso recipe_id ricevuto nell'input.")
    feasible: bool = Field(
        description="False se manca un ingrediente essenziale e niente in dispensa ne svolge il ruolo."
    )
    title: str | None = Field(
        description="Obbligatorio se feasible è true. Identico all'originale se substitutions è vuoto."
    )
    steps: list[str] = Field(
        description="Procedimento con le sostituzioni applicate. Vuoto se feasible è false",
    )
    substitutions: list[Substitution] = Field(
        description="Una voce per ingrediente sostituito- Vuota se feasible è false.",
    )
    unfeasible_reason: str | None = Field(
        description="Obbligatorio se feasible è false: quale ingrediente e perché.",
    )

    @model_validator(mode="after")
    def coherent(self) -> AdaptedRecipe:
        if self.feasible and not (self.title and self.steps):
            raise ValueError("feasible=True but title or steps are empty")
        if not self.feasible and not self.unfeasible_reason:
            raise ValueError("feasible=False without unfeasible_reason")
        if not self.feasible and self.steps:
            raise ValueError("feasible=False but contains steps")
        return self


@lru_cache
def get_client() -> genai.Client:
    """Creates the Gemini Client and stores it in the cache"""
    settings = get_settings()
    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS),
    )
    # Build the lazy `interactions`, avoiding multiple copies in parallel threads
    _ = client.interactions
    return client


def format_recipe(recipe: dict) -> str:
    lines = [f"Titolo: {recipe['title']}", "", "Ingredienti:"]
    for i in recipe["ingredients"]:
        state = f", {i['required_state']}" if i["required_state"] else ""
        lines.append(f"- {i['key']} ({i['as_written']}, {i['quantity']}{state})")
    lines += ["", "Procedimento:"]
    lines += [f"{n}. {s}" for n, s in enumerate(recipe["instructions"], 1)]
    return "\n".join(lines)


def build_input(
    recipe: dict, pantry: list[str], other_titles: tuple[str, ...] = ()
) -> str:
    text = (
        f"-----Ricetta Originale (recipe_id: {recipe['id']})-----\n"
        f"{format_recipe(recipe)}\n\n"
        f"-----Dispensa-----\n{', '.join(pantry)}\n"
    )
    if other_titles:
        text += f"\n-----Altre ricette già proposte-----\n{', '.join(other_titles)}\n"
    return text


def adapt(
    recipe: dict, pantry: list[str], other_titles: tuple[str, ...] = ()
) -> AdaptedRecipe:
    interaction = get_client().interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_INSTRUCTION,
        input=build_input(recipe, pantry, other_titles),
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": AdaptedRecipe.model_json_schema(),
        },
        generation_config={"thinking_level": "low"},
    )
    return AdaptedRecipe.model_validate_json(interaction.output_text)
