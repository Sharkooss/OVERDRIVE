# 2026-08-24 — Kit modulaire, lot 2 : les 16 modules de structure

> Prérequis du J15. Le blockout de `L_W1_01_Ignition` n'avait **aucune dalle** sur quoi se poser :
> le kit était à 7 modules sur 23 et pas un seul `Floor_*` n'existait.
> Le kit modulaire de `SPEC_LEVELDESIGN §3` est **complet en source** à l'issue de ce lot.

## Livrables

| | |
|---|---|
| Fichier de travail | `Art_Source/OD_Modules_Structure.blend` (**neuf** — `OD_Modules_Traversal.blend` non touché) |
| Exports | `Art_Source/EnvKit_Modules/` — 16 FBX, `UCX_` inclus |
| Assets UE | **aucun pour l'instant** — l'import est la première tâche du J15, éditeur fermé au moment du commit |
| Aperçus | `Art_Source/Preview/modules_lot2_*.png` (5 planches, silhouette 68 × 68 × 176 uu à l'échelle) |
| Budget | **364 tris pour les 16** (8 à 48 par module ; plafond `SPEC_ART_DIRECTION §7.1` : 50–300 **par module**) |

Détail coté : `SPEC_LEVELDESIGN §3`, tableau « Lot 2 ».

## Pourquoi un fichier .blend séparé

Le lot 1 est validé et importé. Rouvrir son `.blend` pour y ajouter 16 objets, c'était mettre
7 assets qui marchent à portée d'un mauvais script, pour zéro bénéfice. Les deux fichiers portent
des matériaux de même nom (`M_OD_*`), donc rien ne diverge côté slots. Le kit vit en deux sources :
`OD_Modules_Traversal.blend` (traversée) et `OD_Modules_Structure.blend` (structure).

## Les conventions ont été mesurées, pas relues

Avant de produire quoi que ce soit, `OD_Modules_Traversal.blend` a été ouvert et **dumpé** :
bornes locales, comptes de tris, noms de slots, noms des `UCX_`. Trois choses en sont sorties, dont
deux qu'aucune doc n'énonce :

1. **Les modules sont des boîtes séparées jointes, faces internes conservées.** `Platform_400` fait
   36 tris = 3 × 12, pas un cube découpé (qui en ferait 28). C'est ce qui explique que les bandes de
   couleur soient des tranches pleine épaisseur : ce sont littéralement des boîtes empilées.
   Les 16 nouveaux sont bâtis pareil.
2. **Le pivot coin s'obtient en bâtissant en Y négatif dans Blender** (`X 0→+L`, `Y −W→0`, `Z 0→+H`),
   parce que Y bascule à l'export (`12_PIEGES §5.13`). Les modules à pivot bas/centre (`Pillar_*`,
   `Arch_*`) sont symétriques en X et Y.
3. **Slot 0 = `M_OD_White_Structure`, slot 1 = l'accent.** Les `UCX_` portent aussi un slot et une UV.

Le kit de 40 props a été dumpé aussi, pour trancher deux points d'aspect que §3 laissait ouverts
(voir plus bas). `SM_Warning_Barrier` porte **52 faces** de `M_OD_Red_Danger` : les hachures de
danger se font en géométrie sur ce projet, ce n'est pas une invention de ce lot.

## Les quatre arbitrages d'aspect

| Point | Décision | Fondement |
|---|---|---|
| `Block_200`, `Beam_1600` | **liseré `OD_Red_Traversal` sur les flancs, à 20 uu du sommet ; dessus blanc** | §3 les range dans la famille « blanc, aucune couleur », §5.2.1 les nomme explicitement sous « Franchissable / sautable → `OD_Red_Traversal` ». **Contradiction réelle dans la doc.** §5.2.1 est la plus spécifique, et `SM_AC_Unit_Small` (200³, kit de props) fait déjà exactement ça. Le dessus reste blanc comme sur `Platform_400/800` |
| `Ramp_1600x400`, `Ramp_800x400` | bande de crête `OD_Red_Traversal` (200 uu / 100 uu le long de X) | §3 : « `Ramp_*` **de lancement** → liseré `OD_Red_Traversal` ». `Ramp_800x800` (45°) n'est pas une rampe de lancement (§3, rôle : « franchissable mais coûteux ») → il reste blanc |
| `Arch_800/1600` | tranche `OD_Purple_Primary` de 100 uu sous le linteau, **pas de chevrons en géométrie** | aligné sur `Gate_Slide` (lot 1), qui porte un panneau plein et laisse le chevron au `MI_`. La tranche est pleine épaisseur : le portail se lit des deux côtés **et par en dessous** quand on passe sous le linteau |
| `Hazard_400` | 5 bandes diagonales de **113 uu de large perpendiculaire**, `OD_Navy_Ink` sur fond `OD_Red_Danger` | §3 : « `OD_Red_Danger` + hachures diagonales foncées ». Le pas est calé pour respecter §5.3 : **jamais de rayure < 100 uu** — un pas naïf de 100 uu sur la diagonale n'aurait donné que 71 uu perpendiculaires |

## Vérifié

**Dans Blender, par relecture après écriture, jamais par l'outil qui venait d'écrire** — les 16
dimensions au uu près contre le tableau de §3 · les 16 bornes minimales (pivot coin `Y−` ou bas/centre) ·
transforms identité et origine à (0,0,0) sur les 38 objets · **volume signé positif** sur les 16
(normales sorties) · UV0 présente partout · ouvertures contrôlées sur les sommets, pas sur les bornes :
`Arch_800` **Y −400→400 = 800, Z 0→800** · `Arch_1600` **Y −800→800 = 1600, Z 0→1600** ·
`Tunnel_1600` intérieur **Y −900→−100 = 800, Z 0→500**.

**Localisation des matériaux d'accent relue face par face** — c'est le contrôle qui a évité de livrer
une erreur invisible sur un rendu : sur les rampes, la face `Red_Traversal` est bien **unique** et sur
la surface pentue (normale `−0.24, 0, 0.97`), pas sur la face arrière verticale, ce que l'aperçu
laissait craindre. Sur `Block_200`, les 4 faces rouges sont à `Z = 170` et le dessus à `Z = 200`
est blanc.

**Sur les FBX, par lecture brute du fichier** (`Tools/fbx_probe.py`, ni Blender ni UE) :
`UnitScaleFactor = 1.0`, facteur m→cm porté par le `Lcl Scaling` du nœud objet — **structure
identique au témoin `SM_Module_Platform_800.fbx` du lot 1**, qui s'est importé correctement le
2026-08-19. C'est la seule vérification d'export possible sans ouvrir l'éditeur, et elle compare à
un fichier dont on sait qu'il marche plutôt qu'à une doc.

## Ce qui n'est PAS fait

- ~~**L'import UE.**~~ ✅ **Fait le jour même**, éditeur rouvert — voir
  `2026-08-24_J15_Import_Et_Materiaux.md`. Les 16 sont dans le moteur, relus asset par asset,
  preset `OD_LevelGeo` posé. **Le kit est complet : 23/23.**
- ~~**Aucun `MI_`.**~~ ✅ **Dette du lot 1 soldée le jour même** : `M_Env_Base`, `M_Env_Emissive`
  et 13 `MI_Env_*` créés, assignés aux 63 meshes d'environnement.
- **Aucun module posé dans un niveau.** C'est la suite du J15.
- **L'aspect n'est vu par personne** — les intensités d'émissif restent à trancher en jeu.

## Correction de doc

`SPEC_LEVELDESIGN §3` annonçait « Restent 16 modules » puis n'en énumérait que **15** :
`Ramp_1600x400` manquait à la liste alors qu'il figure dans le tableau des 23 et que `§6.2`
(pattern « The High Line ») s'appuie dessus nommément. Il a été produit. La ligne est corrigée.
