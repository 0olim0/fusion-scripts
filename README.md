# fusion-scripts

Pont entre Vibe (agent IA) et Fusion 360 : demande une piece a Vibe, elle est construite automatiquement dans Fusion.

## Installation (une seule fois)

1. Telecharge le repo : bouton vert **Code** → **Download ZIP**, puis decompresse-le.
2. Ouvre Fusion 360 → onglet **Utilitaires** → **Modules complementaires** (Scripts and Add-Ins).
3. Onglet **Modules complementaires** → bouton vert **+** en bas → selectionne le dossier `VibeAssistant`.
4. Coche **Executer au demarrage**, selectionne `VibeAssistant` dans la liste → **Executer**.
5. Une fenetre confirme le demarrage. C'est installe.

## Fonctionnement

- L'assistant interroge GitHub toutes les 90 secondes et cherche des branches `vibe/job-*`.
- Chaque branche job contient un `queue.json` (liste de scripts) et les scripts dans `jobs/`.
- Les scripts Python (API Fusion 360) sont executes dans le document ouvert : la piece apparait avec son historique complet.
- Les branches deja traitees sont memorisees localement dans `vibe_state.json` (jamais executees deux fois).


## Blender

L'addon Blender `blender/vibe_blender.py` fait la meme chose cote Blender :
panneau "Vibe" dans la vue 3D (touche N), recherche les branches `vibe/job-*`
toutes les 60 secondes, execute les scripts Blender (bpy) listes dans chaque
`queue.json`, et memorise localement les jobs deja executes dans
`vibe_blender_state.json`.

Boutons : Demarrer / Arreter, Verifier maintenant (recherche immediate),
Oublier les jobs executes (pour retester).
