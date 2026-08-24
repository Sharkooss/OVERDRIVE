# 2026-08-24 — J15 (2/3) : `BP_LightingRig`, et l'écart E tranché

> Les deux dernières dettes ouvertes du lot 1. Le rig manquait depuis la **semaine 1** selon
> `SPEC_ART_DIRECTION §13`, et sans lui il n'y a pas de soleil réglé : le point 1 de la checklist
> matériaux (*« un `Floor_1600` doit être franchement clair »*) était intestable.

## Livrables

| Asset | Chemin |
|---|---|
| `PDA_WorldData` | `Data/DataAssets/` — **17 champs**, tous `Instance Editable`, 6 catégories |
| `DA_World_W1_Ascension` · `_W2_Redline` · `_Boss01` · `_Boss02` | `Data/DataAssets/` |
| `BP_LightingRig` | `Art/Lighting/` — 4 composants, **29 nœuds**, compile en `warnings_as_errors` |

Scripts : `Saved/j15_worlddata.py`, `j15_rig_components.py`, `j15_rig_graph.py`, `j15_worlds.py`.

## 1. Le rig

**Les réglages invariants sont sur les composants, ce qui varie est dans le DataAsset.** C'est la
seule répartition qui tient la promesse de `§5.4` — *« changer de monde = un seul DataAsset à
échanger »*. Concrètement : `Movable`, `castShadows`, `lightSourceAngle 1.5`,
`dynamicShadowDistanceMovableLight 20000`, `bCastVolumetricShadow ✘`, `SLS_CapturedScene` +
`bRealTimeCapture`, `multiScatteringFactor 0.75`, `fogHeightFalloff 0.15`, `startDistance 2000`,
`directionalInscatteringExponent 4.0`, `bEnableVolumetricFog ✘` sont posés **une fois** sur les
composants ; couleurs, intensités, rotation du soleil et densité de fog arrivent au `BeginPlay`.

Le graphe suit `§5.4` dans l'ordre, avec un garde `IsValid` sur `WorldData` qui imprime un message
explicite plutôt que de planter silencieusement sur un rig posé sans DataAsset.

### Deux décisions techniques

**`SunDirection` est dérivé, pas recopié.** Le champ `PDA_WorldData.SunDirection` est **supprimé**.
`SPEC_ART_DIRECTION §5.4` signalait déjà que sa définition v1 (« direction du `N·L` simulé, rendu
Unlit ») était caduque et que `SunRotation` la remplaçait. Garder les deux, c'était garantir qu'un
jour l'un serait modifié et pas l'autre, **sans que rien ne le signale**. Le rig lit donc
`GetForwardVector` du composant `Sun` **après** `SetWorldRotation` : ce qui part dans
`MPC_Global.SunDirection` est la direction du vrai soleil, par construction.

**`bSRGB` reste à `true` sur `SetLightColor`.** La couleur vient d'un `LinearColor` du DataAsset, et
`LightColor` est un `FColor` 8 bits : `ToFColor(true)` applique l'encodage sRGB attendu. Mettre
`false` — le réflexe quand on vient de passer une heure à convertir des HEX en linéaire — assombrirait
la lumière. Ce n'est pas la même conversion que celle des `MI_` : ici on **sort** du linéaire.

## 2. Une limite du moteur, pas un oubli

`§5.4` étape 2 demande `SkyAtmosphere ← SkyZenithColor, SkyHorizonColor`.
**Ce n'est pas implémentable en Blueprint.** `USkyAtmosphereComponent` n'expose **aucun** setter de
couleur — la recherche de nœuds sur `SkyAtmosphere|` ne rend que `GetSkyAtmosphereComponent`. Son
ciel est physique : il se dérive du Rayleigh scattering et de la couleur du soleil, pas d'un couple
zénith/horizon qu'on écrirait.

Ce qui a été fait à la place : les deux champs restent dans `PDA_WorldData`, renseignés depuis
`PALETTE §4`, **marqués comme non appliqués** dans `08_DATA_SCHEMAS §3` et dans `§5.4`. La teinte du
ciel par monde passe réellement par `SunColor` + `FogColor` + `FogDensity`, qui sont appliqués.

**Le point important est de l'avoir écrit.** Un champ renseigné qui ne pilote rien est exactement le
piège `12_PIEGES §6.24` ; non documenté, il aurait coûté une session au J22 à chercher pourquoi
changer le zénith ne fait rien.

## 3. Les valeurs des 3 autres mondes sont inventées, et marquées comme telles

`PALETTE §4` donnait les couleurs des 4 ambiances, mais décrivait le soleil par des mots :
« zénith », « rasant », « diffus », « contre-jour ». `BP_LightingRig` a besoin de nombres.

Seul World 1 était chiffré (`§5.1` : Pitch −48 / Yaw −35, 6.0 lux, Sky 1.8). Les trois autres ont été
traduits, saisis dans les DataAssets, **et écrits dans `PALETTE §4.1` avec la mention `[À CALIBRER]`**
— R3. Ils ne sont pas justes, ils sont *plausibles et visibles* : personne ne les prendra pour des
valeurs validées.

## 4. Écart E — tranché : les 40 props restent ensemble

L'argument *pour* déplacer les 8 bâtiments et toits vers `Modules/` a été **mesuré avant d'être
écarté**, pas balayé : `SM_Rooftop_Large` fait **3200 × 3200 × 100** — une dalle plus grande que
`Floor_1600` — et `SM_Building_Tall` fait 3200 uu de haut. Ce ne sont pas des décorations.

**Ce qui l'emporte : il n'existe aucune ligne de coupe défendable.** Si le critère est la taille, où
s'arrête-t-elle — `SM_Rooftop_Slope` (1600) part, `SM_Water_Tank` (800) reste, et on ré-arbitre à
chaque prop ? Si le critère est « collisionnable », **les 41 le sont**, donc la clause de `§3`
(*« hors props de décor non collisionnables »*) ne départage rien non plus.

Les 40 props sortent d'**un seul `.blend`**, avec les mêmes conventions de pivot, de slot et de
collision. Les séparer coûterait l'invariant qui a de la valeur : **`Modules/` contient exactement
les 23 `SM_Module_*`, et rien d'autre** — une règle qu'un script vérifie, là où « le kit plus huit
bâtiments » ne se vérifie pas. Un mesh fonctionne depuis n'importe quel dossier : le déplacement
n'apportait rien au gameplay et faisait perdre la seule garantie contrôlable des deux dossiers.

**Aucun `move` n'a été exécuté.** Écart E fermé dans `SPEC_LEVELDESIGN §3.1`.

## 5. Vérifié

- **Les 4 composants relus un par un** après écriture : les 11 réglages statiques sont conformes
  (les seuls « écarts » du diff sont la précision flottante — `0.00800000037` pour `0.008` — et le
  rendu d'enum `"Disabled"` pour `0`).
- **Le graphe recompté : 29 nœuds**, exactement ceux du DSL. Les deux événements fantômes
  (`EventTick`, `EventActorBeginOverlap`) qu'UE pose dans tout Actor neuf ont été supprimés, et le
  recomptage est passé de 31 à 29 — l'échafaudage est retiré et c'est **prouvé**, pas affirmé.
- **Compilation en `warnings_as_errors: true`**, propre, et `Saved/Logs/OVERDRIVE.log` relu depuis un
  marqueur pris avant : zéro `LogBlueprint: Error|Warning`.
- **Les 4 DataAssets relus champ par champ** contre `PALETTE §4` : conformes, couleurs en linéaire.
- **Sur le DISQUE** (`12_PIEGES §5.77`) : `git status` voit les 6 nouveaux `.uasset`.

## 6. Non vérifié

**Le rendu.** Aucun `BP_LightingRig` n'est posé dans un niveau : le `BeginPlay` n'a jamais tourné.
La chaîne DataAsset → composants → `MPC_Global` est correcte *à la lecture*, ce qui — sur ce projet —
ne prouve rien (`R12`, familles `§5.15 / 5.25 / 5.42`). Le premier test réel est la checklist
ci-dessous, et c'est aussi le premier `stat GPU` de référence du projet, toujours jamais pris.

## 7. Checklist de test — pour Louis

1. Ouvre `L_Sandbox_Movement`, pose **un** `BP_LightingRig`, assigne
   `WorldData = DA_World_W1_Ascension`. Supprime les lumières existantes du sandbox —
   `SPEC_ART_DIRECTION §5.5` : **une seule lumière à ombres par niveau, jamais deux**.
2. **PIE.** Si tu vois `« BP_LightingRig : WorldData non assigne »`, le DataAsset n'est pas posé.
3. **Regarde les ombres portées.** Elles doivent être longues (≈ 0,9 × la hauteur) et nettes.
   C'est ce qui fait exister les volumes blancs — `§5.2.2`, parade 1.
4. **Reprends le point 1 de la checklist matériaux** : un `Floor_1600` doit être franchement clair.
   Maintenant qu'il y a un vrai soleil, ce test veut enfin dire quelque chose.
5. **`stat GPU`** — cible **< 10 ms** (`§5.5`). C'est le premier relevé de référence du projet.
   Note le chiffre, c'est lui qui décidera de l'ordre de coupe si ça dérape.
6. Les 3 autres `DA_World_*` ont des valeurs de soleil **inventées** (`PALETTE §4.1`, `[À CALIBRER]`).
   Ne les juge pas avant le J22 — ou dis-moi les angles que tu veux.
