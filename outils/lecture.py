"""
Lecture des fichiers .txt et .csv du spectromètre.

Ce fichier contient toute la partie "technique" : il sait lire un fichier .txt,
un fichier .csv Thorlabs, et regrouper les fichiers d'une mesure dans un seul
tableau de nombres.

Si un jour le format des fichiers change, c'est CE fichier (et lui seul)
qu'il faudra adapter.
"""

from datetime import datetime
from pathlib import Path

import numpy as np

# Ligne qui sépare l'en-tête (infos) des données (nombres)
MARQUEUR_DEBUT_DONNEES = ">>>>>Begin Spectral Data<<<<<"


def _lire_date(entete):
    """Lit la ligne 'Date: Fri Oct 30 13:42:47 CET 2026' et renvoie un texte
    au format 2026-10-30 13:42:47. Renvoie '' si la ligne est absente ou illisible."""
    for ligne in entete.splitlines():
        if ligne.startswith("Date:"):
            morceaux = ligne.replace("Date:", "").split()
            try:
                # morceaux = ['Fri', 'Oct', '30', '13:42:47', 'CET', '2026']
                date = datetime.strptime(
                    f"{morceaux[1]} {morceaux[2]} {morceaux[3]} {morceaux[5]}",
                    "%b %d %H:%M:%S %Y",
                )
                return date.strftime("%Y-%m-%d %H:%M:%S")
            except (IndexError, ValueError):
                return ""
    return ""


def _lire_temps_integration(entete):
    """Lit la ligne 'Integration Time (sec): 1,000000E-1' (virgule décimale).
    Renvoie un nombre, ou 'nan' (= "pas un nombre") si introuvable."""
    for ligne in entete.splitlines():
        if ligne.startswith("Integration Time"):
            valeur = ligne.split(":", 1)[1].strip().replace(",", ".")
            try:
                return float(valeur)
            except ValueError:
                return float("nan")
    return float("nan")


def _lire_fichier_txt(chemin):
    texte = Path(chemin).read_text(encoding="utf-8", errors="replace")

    if MARQUEUR_DEBUT_DONNEES not in texte:
        raise ValueError(f"Marqueur de début de données introuvable dans {chemin}")

    entete, donnees = texte.split(MARQUEUR_DEBUT_DONNEES, 1)

    # Les nombres utilisent la virgule comme séparateur décimal (ex : 440,321).
    # On la remplace par un point, puis on convertit tout le bloc d'un coup.
    try:
        nombres = np.array(donnees.replace(",", ".").split(), dtype=float)
    except ValueError:
        raise ValueError(f"Données illisibles dans {chemin}") from None

    if nombres.size == 0 or nombres.size % 2 != 0:
        raise ValueError(f"Données illisibles dans {chemin}")

    # Une ligne = 2 nombres : longueur d'onde, intensité
    nombres = nombres.reshape(-1, 2)
    return nombres[:, 0], nombres[:, 1], _lire_date(entete), _lire_temps_integration(entete)


def _lire_fichier_csv(chemin):
    lignes = Path(chemin).read_text(encoding="utf-8", errors="replace").splitlines()

    try:
        debut_donnees = lignes.index("[Data]")
    except ValueError:
        raise ValueError(f"Section [Data] introuvable dans {chemin}") from None

    entete = {}
    for ligne in lignes[:debut_donnees]:
        if ligne.startswith("#") and ";" in ligne:
            cle, valeur = ligne[1:].split(";", 1)
            entete[cle] = valeur.strip()

    fin_donnees = lignes[debut_donnees + 1 :]
    if "[EndOfFile]" in fin_donnees:
        fin_donnees = fin_donnees[: fin_donnees.index("[EndOfFile]")]

    try:
        nombres = np.array(
            [
                [float(valeur) for valeur in ligne.split(";")]
                for ligne in fin_donnees
                if ligne.strip()
            ],
            dtype=float,
        )
    except ValueError:
        raise ValueError(f"Données illisibles dans {chemin}") from None

    if nombres.size == 0 or nombres.ndim != 2 or nombres.shape[1] != 2:
        raise ValueError(f"Données illisibles dans {chemin}")

    date = ""
    try:
        date = datetime.strptime(
            f"{entete['Date']} {entete['Time'][:6]}",
            "%Y%m%d %H%M%S",
        ).strftime("%Y-%m-%d %H:%M:%S")
    except (KeyError, ValueError):
        pass

    try:
        # Le CSV Thorlabs exprime ce temps en millisecondes; le tableau utilise des secondes.
        temps_integration = float(entete["IntegrationTime"]) / 1000
    except (KeyError, ValueError):
        temps_integration = float("nan")

    return nombres[:, 0], nombres[:, 1], date, temps_integration


def lire_fichier(chemin):
    """Lit un spectre .txt ou .csv et renvoie les données et métadonnées."""
    chemin = Path(chemin)
    if chemin.suffix.lower() == ".csv":
        return _lire_fichier_csv(chemin)
    if chemin.suffix.lower() == ".txt":
        return _lire_fichier_txt(chemin)
    raise ValueError(f"Format de fichier non pris en charge : {chemin}")


def _convertir_dossier(dossier_mesure, fichiers):
    """Lit les spectres d'une mesure et les empile dans un grand tableau."""
    longueurs_onde_ref = None
    liste_intensites, noms, dates, temps = [], [], [], []

    for i, fichier in enumerate(fichiers, start=1):
        try:
            lam, inten, date, tint = lire_fichier(fichier)
        except ValueError as erreur:
            print(f"    ! Fichier ignoré : {erreur}")
            continue

        if longueurs_onde_ref is None:
            longueurs_onde_ref = lam
        elif lam.shape != longueurs_onde_ref.shape or not np.allclose(
            lam, longueurs_onde_ref, atol=1e-3
        ):
            # Axe différent des autres fichiers : on ne peut pas les comparer
            print(f"    ! Fichier ignoré (axe de longueurs d'onde différent) : {fichier.name}")
            continue

        liste_intensites.append(inten)
        noms.append(fichier.name)
        dates.append(date)
        temps.append(tint)

        if i % 200 == 0:
            print(f"    ... {i}/{len(fichiers)} fichiers lus")

    if not liste_intensites:
        raise ValueError(f"Aucun fichier lisible dans {dossier_mesure}")

    return {
        "longueurs_onde": longueurs_onde_ref,
        "intensites": np.vstack(liste_intensites),  # 1 ligne par fichier
        "fichiers": np.array(noms),
        "dates": np.array(dates),
        "temps_integration": np.array(temps),
    }


def charger_mesure(dossier_mesure, dossier_converties):
    """Renvoie les données d'une mesure (= un dossier de fichiers .txt).

    - 1re fois : lit tous les .txt et .csv (lent) et sauvegarde une copie rapide
      dans donnees/converties/<nom_mesure>.npz
    - Fois suivantes : relit directement la copie (quasi instantané),
      sauf si des fichiers ont été ajoutés, retirés ou modifiés.
    """
    dossier_mesure = Path(dossier_mesure)
    dossier_converties = Path(dossier_converties)
    dossier_converties.mkdir(parents=True, exist_ok=True)

    fichiers = sorted(
        fichier
        for fichier in dossier_mesure.iterdir()
        if fichier.is_file() and fichier.suffix.lower() in {".txt", ".csv"}
    )
    if not fichiers:
        raise ValueError(f"Aucun fichier .txt ou .csv dans {dossier_mesure}")

    copie = dossier_converties / f"{dossier_mesure.name}.npz"

    # La copie rapide est-elle encore valable ?
    if copie.exists():
        plus_recent_fichier = max(f.stat().st_mtime for f in fichiers)
        if copie.stat().st_mtime >= plus_recent_fichier:
            contenu = np.load(copie, allow_pickle=False)
            mesure = {cle: contenu[cle] for cle in contenu.files}
            nb_fichiers_cache = mesure.get(
                "nb_fichiers", mesure.get("nb_fichiers_txt", np.array(-1))
            )
            # Vérifie aussi les noms pour détecter les remplacements à nombre constant.
            if (
                int(nb_fichiers_cache) == len(fichiers)
                and set(mesure["fichiers"]) == {fichier.name for fichier in fichiers}
            ):
                print(f"    Copie rapide utilisée ({len(mesure['fichiers'])} spectres)")
                mesure["nom"] = dossier_mesure.name
                return mesure

    print(f"    Lecture de {len(fichiers)} fichiers .txt/.csv (un peu long)...")
    mesure = _convertir_dossier(dossier_mesure, fichiers)
    mesure["nb_fichiers"] = np.array(len(fichiers))
    np.savez_compressed(copie, **mesure)
    mesure["nom"] = dossier_mesure.name
    return mesure
