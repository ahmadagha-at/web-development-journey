import json
import os

import httpx
import pytest

from app import rag

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_SEMANTIC_TESTS") != "1",
    reason="Set RUN_SEMANTIC_TESTS=1 to run local semantic integration tests.",
)

QUESTION = (
    "Wie viel elektrische Energie erzeugt die Photovoltaik-Dachanlage der "
    "Sonnenhofschule in Leipzig pro Jahr, und seit wann ist sie in Betrieb?"
)
ENERGY_FACT = (
    "Die Anlage produziert im Jahresmittel 4.200 Kilowattstunden elektrische Energie."
)
INSTALLATION_FACT = (
    "Die Dach-Photovoltaikanlage der Sonnenhofschule in Leipzig nahm am 3. Mai 2021 den Betrieb auf."
)
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def mock_groq(monkeypatch):
    def post(url, **kwargs):
        assert url == GROQ_URL
        data = json.loads(kwargs["json"]["messages"][1]["content"])
        evidence = []
        if data["question"] == QUESTION:
            indexes = {}
            for index, passage in data["passages"].items():
                for quote in (ENERGY_FACT, INSTALLATION_FACT):
                    if quote in passage:
                        indexes[quote] = int(index)
            if len(indexes) == 2:
                evidence = [
                    {"index": indexes[quote], "quote": quote}
                    for quote in (ENERGY_FACT, INSTALLATION_FACT)
                ]

        content = json.dumps({"evidence": evidence}, ensure_ascii=False)
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": content}}]},
        )

    monkeypatch.setattr(rag.httpx, "post", post)


def test_local_semantic_retrieval_grounding_citations_restart_and_deletion(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("GROQ_API_KEY", "local-test-key")
    mock_groq(monkeypatch)

    index = rag.Rag(tmp_path)
    index.index(
        "energy-report",
        "energiebericht.pdf",
        [
            "Der Schulhof wurde im Frühjahr neu gestaltet und mit Sitzbänken ausgestattet.",
            "An der Sonnenhofschule in Leipzig steht auf dem Dach eine Photovoltaikanlage. "
            + ENERGY_FACT,
        ],
    )
    index.index(
        "installation-report",
        "inbetriebnahme.pdf",
        [
            "Die Schule veranstaltet jedes Jahr einen Tag der offenen Tür für Familien.",
            INSTALLATION_FACT,
        ],
    )
    for document_id, filename, text in [
        (
            "distractor-park",
            "grundschule-am-park.pdf",
            "Die Photovoltaikanlage der Grundschule am Park wurde 2019 installiert "
            "und erzeugt 2.100 Kilowattstunden pro Jahr.",
        ),
        (
            "distractor-wind",
            "windenergie.pdf",
            "Eine Windkraftanlage in Leipzig erzeugt jährlich 4.200 Kilowattstunden Strom.",
        ),
        (
            "distractor-school",
            "sonnenhofschule.pdf",
            "Die Sonnenhofschule in Leipzig hat einen großen Schulgarten und eine Sporthalle.",
        ),
        (
            "distractor-solar",
            "solarpark.pdf",
            "Der Solarpark in Dresden nahm im Mai 2021 den Betrieb auf.",
        ),
        (
            "distractor-heat",
            "heizung.pdf",
            "Die Wärmepumpe der Schule wurde im Mai 2021 in Betrieb genommen.",
        ),
    ]:
        index.index(document_id, filename, [text])

    restarted = rag.Rag(tmp_path)
    retrieved = restarted.retrieve(QUESTION)
    retrieved_pages = {(row["document_id"], row["page"]) for row in retrieved}
    assert ("energy-report", 2) in retrieved_pages
    assert ("installation-report", 2) in retrieved_pages

    answer, sources = restarted.ask(QUESTION)
    assert set(answer.split("\n\n")) == {ENERGY_FACT, INSTALLATION_FACT}
    assert {
        (source["document_id"], source["filename"], source["page"], source["excerpt"])
        for source in sources
    } == {
        ("energy-report", "energiebericht.pdf", 2, ENERGY_FACT),
        ("installation-report", "inbetriebnahme.pdf", 2, INSTALLATION_FACT),
    }

    assert restarted.ask("Welche Batteriezellchemie wird in der Anlage verwendet?") == (
        rag.ABSTAIN,
        [],
    )

    restarted.delete("installation-report")
    after_deletion = rag.Rag(tmp_path)
    assert after_deletion.ask(QUESTION) == (rag.ABSTAIN, [])
    assert not any(
        row["document_id"] == "installation-report"
        for row in after_deletion.retrieve(QUESTION)
    )