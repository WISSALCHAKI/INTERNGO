"""Local CV parsing and offer matching for the InternGo prototype."""

from __future__ import annotations

import re
import json
import os
import requests
import zipfile
from html import unescape
from io import BytesIO
from xml.etree import ElementTree


SKILLS = {
    "python": ("Python", "développement"), "java": ("Java", "développement"),
    "javascript": ("JavaScript", "développement"), "typescript": ("TypeScript", "développement"),
    "react": ("React", "développement"), "angular": ("Angular", "développement"),
    "node.js": ("Node.js", "développement"), "fastapi": ("FastAPI", "développement"),
    "django": ("Django", "développement"), "sql": ("SQL", "données"),
    "postgresql": ("PostgreSQL", "données"), "mysql": ("MySQL", "données"),
    "mongodb": ("MongoDB", "données"), "power bi": ("Power BI", "données"),
    "tableau": ("Tableau", "données"), "excel": ("Excel", "bureautique"),
    "machine learning": ("Machine learning", "IA et données"), "intelligence artificielle": ("Intelligence artificielle", "IA et données"),
    "deep learning": ("Deep learning", "IA et données"), "data analysis": ("Analyse de données", "IA et données"),
    "analyse de données": ("Analyse de données", "IA et données"), "aws": ("AWS", "cloud"),
    "azure": ("Azure", "cloud"), "docker": ("Docker", "cloud"), "kubernetes": ("Kubernetes", "cloud"),
    "git": ("Git", "outils"), "linux": ("Linux", "systèmes"), "cybersécurité": ("Cybersécurité", "sécurité"),
    "marketing digital": ("Marketing digital", "marketing"), "seo": ("SEO", "marketing"),
    "communication": ("Communication", "communication"), "gestion de projet": ("Gestion de projet", "gestion"),
    "scrum": ("Scrum", "gestion"), "agile": ("Méthode Agile", "gestion"),
    "comptabilité": ("Comptabilité", "finance"), "finance": ("Finance", "finance"),
    "vente": ("Vente", "commerce"), "négociation": ("Négociation", "commerce"),
    "service client": ("Service client", "relation client"), "français": ("Français", "langues"),
    "anglais": ("Anglais", "langues"), "arabe": ("Arabe", "langues"),
    "espagnol": ("Espagnol", "langues"), "word": ("Word", "bureautique"),
}


def extract_text(filename: str, content: bytes) -> str:
    extension = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if extension == "txt":
        return content.decode("utf-8", errors="replace")
    if extension == "docx":
        with zipfile.ZipFile(BytesIO(content)) as archive:
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)
        return " ".join(node.text or "" for node in root.iter() if node.tag.endswith("}t"))
    if extension == "pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("La lecture PDF nécessite pypdf. Installez les dépendances du projet.") from exc
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError("Format non pris en charge. Importez un fichier PDF, DOCX ou TXT.")


def _find_skills(text: str) -> list[str]:
    normalized = text.casefold()
    return sorted({label for term, (label, _) in SKILLS.items()
                   if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", normalized)})


def analyze_cv(text: str, offers: list[dict], use_ai: bool = False) -> dict:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) < 80:
        raise ValueError("Le texte du CV est trop court ou illisible. Essayez un PDF avec texte sélectionnable, un DOCX ou un TXT.")
    cv_skills = _find_skills(clean)
    safe_summary = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b|(?:\+?\d[\d .()-]{7,}\d)", "", clean)
    summary_parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", safe_summary) if len(part.strip()) > 35]
    summary = " ".join(summary_parts[:2])[:420]
    if not summary:
        summary = f"Profil identifié à partir de {len(clean.split())} mots, avec {len(cv_skills)} compétence(s) repérée(s)."

    matches = []
    all_missing: set[str] = set()
    for offer in offers:
        offer_text = " ".join(str(offer.get(key) or "") for key in
                               ("titre_poste", "description", "competences", "secteur", "experience", "niveau_etudes"))
        required = _find_skills(offer_text)
        matched = [skill for skill in required if skill.casefold() in {item.casefold() for item in cv_skills}]
        missing = [skill for skill in required if skill not in matched]
        skill_score = round(100 * len(matched) / len(required)) if required else 50
        title_words = {w for w in re.findall(r"[a-zA-ZÀ-ÿ]{4,}", (offer.get("titre_poste") or "").casefold())}
        cv_words = set(re.findall(r"[a-zA-ZÀ-ÿ]{4,}", clean.casefold()))
        title_score = min(100, 25 * len(title_words & cv_words)) if title_words else 0
        score = round(skill_score * 0.8 + title_score * 0.2) if required else title_score
        matches.append({
            "offer_id": offer.get("offer_id"), "titre_poste": offer.get("titre_poste") or "Poste sans titre",
            "entreprise": offer.get("nom_entreprise_source") or "Entreprise non précisée",
            "ville": offer.get("ville"), "url_offre": offer.get("url_offre"),
            "score": max(0, min(100, score)), "competences_communes": matched,
            "competences_a_developper": missing[:8], "methode": "Correspondance de compétences et de termes du poste",
        })
        all_missing.update(missing)
    matches.sort(key=lambda item: item["score"], reverse=True)
    result = {
        "resume": summary, "competences": cv_skills,
        "conseils": [f"Si vous maîtrisez réellement {skill}, ajoutez un exemple concret ou un résultat mesurable dans votre CV."
                     for skill in sorted(all_missing)[:8]],
        "offres_analysees": len(matches), "offres": matches,
        "methode": "Analyse locale du texte et correspondance de compétences (prototype explicable).",
        "ia_generative_utilisee": False,
    }
    if use_ai:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("L’analyse générative est désactivée : configurez GROQ_API_KEY dans le fichier .env du serveur. Le CV n’a pas été transmis.")
        # Only send CV text after the user explicitly opts in from the interface.
        prompt = {
            "cv": clean[:10000],
            "competences_detectees": cv_skills,
            "offres": [{"offer_id": o["offer_id"], "titre": o["titre_poste"],
                        "entreprise": o["entreprise"], "ville": o["ville"],
                        "score_initial": o["score"],
                        "competences_communes": o["competences_communes"],
                        "competences_a_developper": o["competences_a_developper"]}
                       for o in matches],
        }
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
                      "messages": [
                          {"role": "system", "content": "Tu es un conseiller d’orientation. Analyse le CV avec bienveillance et sans inférer l’âge, le genre, la santé ou toute caractéristique protégée. Ne recommande jamais de prétendre maîtriser une compétence absente. Évalue sémantiquement chaque offre fournie et retourne son offer_id, un score entier de 0 à 100, et une justification courte. Réponds en français avec un objet JSON contenant resume (string), conseils (liste de strings), points_forts (liste de strings), evaluations (liste d’objets offer_id, score, justification). Inclue une évaluation pour chaque offre reçue."},
                          {"role": "user", "content": "Analyse ces informations et réponds uniquement avec le JSON demandé.\n" + json.dumps(prompt, ensure_ascii=False)},
                      ],
                      "response_format": {"type": "json_object"}},
                timeout=35,
            )
            response.raise_for_status()
            body = response.json()
            output_text = body["choices"][0]["message"]["content"]
            generated = json.loads(output_text)
            result["resume"] = str(generated.get("resume") or summary)[:1200]
            result["conseils"] = [str(item)[:400] for item in generated.get("conseils", [])[:10]]
            result["points_forts"] = [str(item)[:300] for item in generated.get("points_forts", [])[:8]]
            scores = {str(item.get("offer_id")): item for item in generated.get("evaluations", [])
                      if isinstance(item, dict) and item.get("offer_id") is not None}
            for offre in matches:
                evaluation = scores.get(str(offre.get("offer_id")))
                if evaluation:
                    try:
                        offre["score"] = max(0, min(100, int(evaluation["score"])))
                    except (KeyError, TypeError, ValueError):
                        pass
                    offre["justification"] = str(evaluation.get("justification", ""))[:400]
            matches.sort(key=lambda item: item["score"], reverse=True)
            result["methode"] = "Analyse locale des compatibilités + synthèse par IA générative."
            result["ia_generative_utilisee"] = True
        except (requests.RequestException, KeyError, IndexError, ValueError, TypeError) as exc:
            raise ValueError("Groq Cloud n’a pas renvoyé de résultat exploitable. Vérifiez GROQ_API_KEY et GROQ_MODEL, puis réessayez ou décochez l’option pour utiliser l’analyse locale.") from exc
    return result
