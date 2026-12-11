# gazegrip

**Des yeux et des mains pour les agents IA.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · **Français** · [Español](README.es.md) · [العربية](README.ar.md)

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="Un agent IA ouvre Discord, choisit le serveur Moluva, ouvre #general et marque 14 zones OCR"></a>
</p>

*Onze secondes, un modèle purement textuel : ouvrir Discord, trouver le serveur, lire le canal, vérifier chaque zone marquée. [MP4 en pleine qualité](docs/images/gazegrip-demo.mp4).*

gazegrip est un serveur [MCP](https://modelcontextprotocol.io) local qui donne à un
agent IA votre écran, votre souris, votre clavier et vos fenêtres. Il tourne sous
Windows, macOS et Linux, sur votre machine, sans cloud et sans compte.

L'agent n'a pas besoin d'un modèle de vision. L'OCR renvoie le texte avec ses
coordonnées, l'arbre d'accessibilité de Windows renvoie les contrôles par leur
nom, et la correspondance de modèles trouve les icônes. Un modèle purement textuel
peut quand même suivre « clique sur Enregistrer, attends la boîte de dialogue, lis
le résultat ».

```
[ Agent IA ] ──MCP──> [ gazegrip ] ──> écran · souris · clavier · fenêtres · presse-papiers
                                       OCR · arbre d'accessibilité · modèles · shell
```

![Capture d'écran annotée par gazegrip](docs/demo.png)

*Chaque bloc OCR porte un numéro, pour que l'agent ou une personne vérifie les
coordonnées avant le clic.*

## Ce que voit l'agent

Un salon de jeu est une cible ordinaire. L'agent demande les contrôles par leur
nom et reçoit leurs vraies limites :

![Un salon de jeu avec cinq cibles marquées](docs/images/game-lobby.png)

*Play, Invite friend, la place libre du groupe, le nom du serveur et la zone de
chat. Chaque cadre est mesuré sur l'élément lui-même.*

Le même salon a deux boutons **Join**, un pour une invitation de groupe et un pour
une partie ouverte. Prendre le premier serait un pile ou face :

![Deux boutons Join et une question](docs/images/ambiguous-join.png)

*gazegrip renvoie les deux lignes et demande laquelle choisir. Rien n'est cliqué
avant la réponse.*

Les pages web fonctionnent pareil. Voici ce dépôt avec toutes les régions
marquées :

![La page du dépôt gazegrip avec toutes les régions marquées](docs/images/github-repo.png)

*Actions d'en-tête, onglets, barre de branche, liste de fichiers, README, About,
versions et langages. L'agent peut choisir par libellé ou par index.*

## Installation

Python 3.10 ou plus. [uv](https://docs.astral.sh/uv/) est le chemin le plus court :

```bash
# lancer sans installer
uvx gazegrip serve

# ou installer une commande
pipx install gazegrip
gazegrip doctor
```

Avant la première version PyPI, vous pouvez lancer depuis le dépôt :

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

`doctor` écrit un rapport JSON pour les écrans, le curseur, les fenêtres, le
presse-papiers et le moteur OCR actif :

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["fr"] } }
  }
}
```

`pip install gazegrip` fonctionne de la même façon.

## Connecter l'agent

La commande est toujours `uvx gazegrip serve` en stdio. `GAZEGRIP_SCOPES` dans
l'environnement choisit les permissions.

**Claude Desktop** lit `claude_desktop_config.json` dans
`~/Library/Application Support/Claude/` sous macOS ou `%APPDATA%\Claude\` sous
Windows :

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" }
    }
  }
}
```

Sous Windows, si le client ne trouve pas `uvx`, donnez-lui le chemin complet de
`uvx.exe`.

**Cline et Roo** lisent `cline_mcp_settings.json` avec la même structure
`mcpServers`.

**OpenCode** lit `~/.config/opencode/opencode.jsonc` :

```jsonc
{
  "mcp": {
    "servers": {
      "gazegrip": {
        "type": "local",
        "command": ["uvx", "gazegrip", "serve"],
        "environment": { "GAZEGRIP_SCOPES": "read,input" }
      }
    }
  }
}
```

**Cursor** lit `~/.cursor/mcp.json`, ou `.cursor/mcp.json` dans un projet.

Pour un autre client : `uvx` avec les arguments `["gazegrip", "serve"]`, ou
`gazegrip serve --http --port 8000` pour exposer du HTTP streamable (et SSE là où
le transport n'est pas pris en charge) sur `127.0.0.1`.

## Premier lancement

Une petite boucle qui écrit dans un éditeur et vérifie le résultat :

```
screen_info()                         # lire la disposition une fois
window_focus("Notepad")               # amener l'éditeur au premier plan
type_text("Liste de sortie")          # taper
key_press("ctrl+s")                   # ouvrir la boîte Enregistrer
wait_for_window("Enregistrer sous", state="visible")
click_text("Enregistrer")             # l'OCR trouve le bouton et clique
wait_for_text("Liste de sortie")
screenshot(mark="ocr", save="preuve.png")
```

Les instructions de l'agent dans la poignée de main MCP enseignent cet ordre :

1. `window_focus` et `key_press` : les raccourcis clavier sont le chemin le plus
   fiable.
2. `ui_tree`, `ui_click` et `ui_set_value` : viser les éléments par leur nom.
3. `find_text` et `click_text` : l'OCR quand il n'y a pas de nom accessible.
4. `find_image` et `click_image` : icônes et interfaces canvas.
5. `mouse_click` : coordonnées brutes, en dernier recours.

## Outils

Il y a 33 outils, tous disponibles via MCP. Le tableau complet avec tous les
paramètres est dans le [README anglais](README.md#tools).

- **Voir :** `screenshot`, `ocr`, `find_text`, `pick_text`, `ui_tree`, `ui_find`,
  `find_image`
- **Agir :** `mouse_click`, `mouse_drag`, `mouse_scroll`, `type_text`,
  `key_press`, `window_focus`, `ui_click`, `ui_set_value`, `click_text`,
  `click_image`
- **Attendre :** `wait_for_text`, `wait_for_change`, `wait_for_window`,
  `wait_for_image`, `wait_until_stable`
- **Demander :** `ask_user`

## Attendre que l'écran soit prêt

Les pauses fixes sont la cause habituelle des automatisations fragiles. Ces outils
interrogent l'état et reviennent dès qu'il change :

```json
{ "action": "wait_for_text", "text": "Enregistré", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "Exporter", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
```

En cas de délai dépassé, ils renvoient `ok: false, kind: "timeout"` avec
`elapsed_s` et `attempts`. L'agent peut s'adapter au lieu de deviner.

`wait_until_stable` sert aux menus encore animés. Il revient quand l'image est
restée calme pendant `quiet_s` secondes. Une liste à moitié dessinée produit sinon
des blocs OCR manquants ou fusionnés. Les attentes prennent une image fraîche à
chaque intervalle mais ne relancent l'OCR que si les pixels ont changé
(`ocr_runs`), donc `interval_s=0.2` reste peu coûteux.

## Quand deux contrôles portent le même nom

Toute interface peut afficher deux fois le même libellé : un « Enregistrer » dans
la boîte de dialogue et un autre sur la page derrière, deux champs « Rechercher »,
une icône de fermeture répétée sur chaque carte, deux boutons « Join » dans un
salon. Prendre le premier résultat est un pari.

Les localisateurs renvoient les candidats :

```python
pick_text("Exporter")                    # found=True, ambiguous=True, deux lignes
pick_text("Exporter", context="PDF")     # une ligne : celle qui dit PDF
ui_find("Enregistrer")                   # deux candidats : bouton et élément de menu
find_image("icons/fermer.png")           # chaque endroit où l'icône apparaît
```

Puis agir sur une cible précise :

```python
click_text("Exporter", context="PDF")    # context doit être sur la même ligne
click_image("icons/fermer.png", index=2)
ui_click("Enregistrer", index=0)         # nom accessible et index choisi
```

- `click_text`, `click_image`, `ui_click` et `ui_set_value` utilisent
  `require_unique=true` par défaut. Si plusieurs cibles distinctes correspondent,
  ils refusent, renvoient `candidates` et ne changent rien. `require_unique=false`
  ne convient que si n'importe quel résultat est acceptable.
- `context` est cherché dans la même ligne visuelle, ce qui sépare deux entrées de
  menu au libellé identique. `index=N` choisit délibérément quand aucun texte ne
  distingue les lignes.
- `find_text` renvoie `rows`, `find_image` chaque correspondance, et `ui_find`
  chaque élément avec rôle et limites. L'appelant peut choisir avant de cliquer.
- Un raccourci clavier, un champ de filtrage ou un nom accessible reste une
  meilleure cible quand il en existe un.

Quand une personne est là, demandez au lieu de décider. Un refus porte
`kind="needs_choice"` et une question prête avec une option par candidat :

```python
click_text("Exporter")                     # refuse, options : les deux lignes
click_text("Exporter", on_ambiguous="ask") # demande, puis clique la réponse
ask_user("Quel compte ?", ["travail", "personnel"])
```

`on_ambiguous="ask"` et `ask_user` utilisent l'élicitation MCP quand le client la
prend en charge. Sinon ils renvoient les options, l'agent demande dans son propre
chat et réessaie avec `index=N`. Sans personne à qui demander, le refus est le
bon résultat.

La recette complète est dans
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md).

## Vitesse et tokens

Précision et vitesse ne s'opposent que lorsque chaque vérification relit tout
l'écran. gazegrip garde une capture et une passe OCR vivantes pendant
`GAZEGRIP_CACHE_MS` (1000 ms par défaut) :

- `pick_text` → `click_text` → `find_text` sur un écran inchangé réutilisent le
  même résultat OCR et renvoient `cached: true`. Toute entrée (clic, touche,
  frappe, défilement, focus) l'invalide aussitôt.
- Les attentes prennent toujours une image fraîche, mais sautent l'OCR tant que
  les pixels ne changent pas.
- Une attente revient à la première vérification satisfaite. Il n'y a pas de
  pause minimale.

`GAZEGRIP_CACHE_MS=0` désactive la réutilisation.

### Dépenser la perception, pas les tours

Une capture est une image que le modèle paie à chaque message suivant. Le texte
est presque gratuit. Sur un bureau 1080p, une capture de 1400 px coûte environ
1 470 tokens, 800 px environ 480, un recadrage de la taille d'une carte environ
230, et la même région en texte OCR environ 200.

- Lisez d'abord le texte : `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Prenez une capture pour la disposition, l'apparence ou la preuve, pas avant et
  après chaque action. Recadrez avec `region=` et limitez avec
  `max_width=800..1024`.
- `screenshot(save="preuve.png", include_image=false)` écrit une preuve pour une
  personne sans envoyer l'image au modèle.
- `ocr(compact=true)` renvoie des lignes `texte@x,y` au lieu de blocs complets.
- `click_text(..., expect_text="Exporté")` localise, clique et vérifie en un seul
  appel ; `verified` est la preuve.
- `ask_user` et `on_ambiguous="ask"` transforment une égalité en une question.

Les mesures et les limites honnêtes de l'OCR sont dans
[`docs/SPEED.md`](docs/SPEED.md).

## Une preuve vérifiable

Demandez des cadres numérotés autour de tout ce que l'OCR ou l'arbre UI a trouvé :

```python
screenshot(mark="ocr", save="preuve.png")
```

Chaque cadre porte son index, et `ocr` ou `ui_tree` renvoient le même texte et les
mêmes coordonnées. Une personne, ou un modèle de vision, peut confirmer que
l'agent va cliquer au bon endroit.

Depuis la CLI :

```bash
gazegrip snapshot preuve.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Scénarios

Un scénario est un fichier JSON d'étapes avec des assertions. Lancez-le une fois,
gardez-le dans le dépôt, relancez-le après chaque changement :

```json
{
  "name": "notepad taper et vérifier",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "bonjour de gazegrip" },
    { "action": "assert_text", "text": "bonjour de gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

`--json` donne un rapport lisible par machine, `--continue-on-error` continue
après un échec. Une étape peut être `"optional": true`. Les actions couvrent le
focus, la souris, le clavier, l'OCR, les attentes, les assertions, les captures,
l'arbre UI et le shell ; la liste est dans `ACTIONS` dans
[`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

## Sécurité

Les portées de permission se règlent avec `GAZEGRIP_SCOPES` (par défaut
`read,input`) :

| Portée | Autorise |
| --- | --- |
| `read` | Captures, liste des fenêtres, lecture du presse-papiers, OCR, arbre UI |
| `input` | Souris, clavier, écriture du presse-papiers, focus des fenêtres |
| `system` | Commandes shell, toujours avec approbation |
| `files` | Opérations sur les fichiers (réservé) |

Le comportement d'approbation se règle avec `GAZEGRIP_APPROVAL` :

- `prompt` (par défaut) : les actions risquées affichent une boîte Autoriser/Refuser.
- `auto` : exécuter sans demander, pour les machines de confiance.
- `deny` : refuser toujours les actions risquées.

Chaque décision est ajoutée à `~/.gazegrip/audit.jsonl`. Le texte tapé et le
presse-papiers sont masqués par défaut ; `GAZEGRIP_REDACT=0` désactive cela.
`GAZEGRIP_SHELL_ALLOWLIST` limite `shell_exec` à des préfixes de commande.

> Le texte à l'écran est une donnée non fiable. Un agent qui peut lire une page web
> et lancer des commandes shell peut être trompé. Gardez `system` désactivé pendant
> la lecture de contenu non fiable, et lisez la boîte d'approbation. Voir
> [SECURITY.md](SECURITY.md).

## Plateformes

| Fonction | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Capture d'écran | ✅ | ✅ | ✅ |
| Souris et clavier | ✅ | ✅ | ✅ |
| Liste et focus des fenêtres | ✅ Win32 | ✅ avec `pyobjc-framework-Quartz` | ✅ `wmctrl` ou `xdotool` |
| Arbre d'accessibilité | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Aperçu en direct | ✅ | ✅ | ✅ |

Notes :

- **macOS** demande les permissions Enregistrement de l'écran et Accessibilité
  pour l'application qui lance gazegrip. Installez `pyobjc-framework-Quartz` pour
  la liste des fenêtres ; `uvx` seul ne l'inclut pas.
- **Linux** sous Wayland limite la capture et l'entrée globales à XWayland.
  Utilisez une session X11, ou le portail du compositeur, pour une couverture
  complète.
- **Windows** : un agent non élevé ne peut pas taper dans des fenêtres élevées
  (UIPI), et le bureau sécurisé UAC est inaccessible par conception.

## OCR et langues

gazegrip choisit le moteur automatiquement (`GAZEGRIP_OCR_ENGINE=auto`) :

1. **Windows OCR** (`Windows.Media.Ocr`) lit chaque paquet de langue installé avec
   tout l'Unicode : turc, cyrillique, grec, arabe, japonais, coréen, chinois et
   plus. Aucun téléchargement de modèle. Ajoutez des langues dans
   *Paramètres → Heure et langue*.
2. **RapidOCR** (PP-OCR ONNX embarqué) fonctionne sous macOS et Linux et en
   secours. Son dictionnaire est chinois et anglais, donc les accents peuvent
   disparaître (`bağlılık` devient `baglllik`). La correspondance ignore les
   accents, les recherches fonctionnent quand même.

Vérifiez ce que vous avez :

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

Pour les petits textes d'interface dans les menus, badges et cartes, agrandissez et
augmentez le contraste :

```
ocr(region="...", scale=2, enhance=True)
```

`scale` agrandit avant la reconnaissance et remappe les coordonnées. `enhance`
applique une normalisation de contraste CLAHE. RapidOCR peut pointer vers des
modèles personnalisés avec `GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` et
`GAZEGRIP_OCR_DET_MODEL`.

## Configuration

Chaque réglage est une variable d'environnement avec une valeur par défaut sûre.

| Variable | Défaut | Signification |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Dossier du journal d'audit |
| `GAZEGRIP_SCOPES` | `read,input` | Portées de permission actives |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` ou `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Délai de la boîte, en secondes |
| `GAZEGRIP_AUDIT` | `1` | Écrire le journal JSONL |
| `GAZEGRIP_REDACT` | `1` | Masquer le texte et le presse-papiers |
| `GAZEGRIP_SHELL_ALLOWLIST` | vide | Préfixes de commande séparés par `;` |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Limite de réduction par défaut |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Troncature de la sortie des outils |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` ou `rapidocr` |
| `GAZEGRIP_OCR_LANG` | système | Forcer une langue Windows OCR, par exemple `fr` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Notepad"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## Limites

- **Les applications Electron et Chromium** (VS Code, Slack, Teams) exposent
  souvent des panneaux UIA vides. L'OCR est la voie fiable.
- **Les arbres d'accessibilité** sont réservés à Windows pour l'instant. macOS AX
  et Linux AT-SPI sont sur la feuille de route.
- **Windows OCR** exige le paquet de langue. Sans lui, la couverture latine de
  RapidOCR est utilisée. La roue `winsdk` s'arrête à Python 3.12 ; sous Python
  3.13, gazegrip utilise RapidOCR automatiquement.
- **Les fenêtres élevées** ne peuvent pas être automatisées depuis un processus
  non élevé (UIPI), et le bureau sécurisé UAC reste hors d'atteinte.
- **Wayland** limite la capture et l'entrée globales. Utilisez X11 ou un portail.
- **macOS** demande les permissions d'enregistrement de l'écran et
  d'accessibilité, plus `pyobjc` pour la liste des fenêtres.
- Ce n'est **pas un bac à sable**. C'est un outil d'automatisation local pour une
  personne qui contrôle déjà la machine.

## Dépannage

| Symptôme | Solution |
| --- | --- |
| `screenshot` est noir | permission d'enregistrement de l'écran sous macOS, ou Wayland |
| `window_focus` renvoie `focused: false` | même niveau d'intégrité ; le correctif du verrou d'avant-plan demande la dernière version |
| L'OCR ne trouve rien | installer un paquet de langue Windows, ou essayer `scale=2, enhance=True` |
| L'OCR perd les accents | normal avec RapidOCR ; installer Windows OCR ou un modèle latin |
| `ui_tree` renvoie des panneaux vides | application Electron ; utiliser `find_text` ou `click_text` |
| `shell_exec` refusé | activer la portée `system` et approuver la boîte, ou `GAZEGRIP_APPROVAL=auto` |
| Le client MCP ne montre aucun outil | lancer la commande à la main : `uvx gazegrip serve` |
| Des délais partout | utiliser `wait_for_*` avec un `timeout_s` réaliste et lire `elapsed_s` |

Lancez d'abord `gazegrip doctor`. Il vérifie l'écran, le curseur, les fenêtres, le
presse-papiers et l'OCR en une passe.

## Contribuer

Les rapports de bugs et les pull requests sont bienvenus. Commencez par
[CONTRIBUTING.md](CONTRIBUTING.md) ; les problèmes de sécurité passent par un
avis privé ([SECURITY.md](SECURITY.md)). Les changements sont dans
[CHANGELOG.md](CHANGELOG.md).

Les questions, captures de vos automatisations et idées sont bienvenues sur le
[serveur Discord](https://discord.gg/M4sP3ytmFk).

## Licence

MIT. Voir [LICENSE](LICENSE).

---

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · **Français** · [Español](README.es.md) · [العربية](README.ar.md)
