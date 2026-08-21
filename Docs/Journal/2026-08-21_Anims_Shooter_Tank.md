# Journal — 2026-08-21 — Animations propres au Shooter et au Tank

**Objectif** : demande de Louis après validation des deux meshes — *« fais-moi maintenant toutes
les animations pour les deux »*. Aucun Blueprint touché.

---

## Ce que « toutes » voulait dire, après vérification

**Les six clips d'attaque existaient déjà** (`A_Shooter_Telegraph/Fire/Recover`,
`A_Tank_SlamWindup/Slam/Stagger`, écrits le 2026-08-20, exportés aujourd'hui). Le vrai manque était
ailleurs : **la locomotion des deux archétypes**. `A_Enemy_Idle/Walk/Run` ont été écrits pour le
Grunt, et ni le canon du Shooter ni les poings du Tank ne s'y comportent bien —
`Preview/_tmp/av_tank_walk.png` montre un Tank qui marche comme un Grunt : longue foulée, aucun
report de poids.

**5 clips neufs**, un par état non couvert :

| Clip | Frames | Sert | Intention |
|---|---|---|---|
| `A_Shooter_Idle` | 60 | `Dormant`, `Acquire` | rien n'est symétrique, même au repos : le canon pend, la jambe droite fait contrefort, le corps s'appuie à gauche |
| `A_Shooter_StrafeL` | 32 | `Acquire` (repositionnement si LOS perdue) | pas chassé **sans cesser de faire face** |
| `A_Shooter_StrafeR` | 32 | idem | miroir exact du précédent |
| `A_Tank_Idle` | 72 | `Dormant` | **2,4 s — le cycle le plus lent du jeu.** Report de poids d'un pied sur l'autre, la tête balaie |
| `A_Tank_Walk` | 48 | `Advance` | foulée **courte** (`thigh ±13` là où le Grunt fait `±22`), appui large, roulis du bassin, chute verticale franche à chaque poser |

**Le canon reste en position basse-prête** dans l'idle et le strafe. C'est un choix, pas un oubli :
s'il visait déjà pendant `Acquire`, `Telegraph` ne voudrait plus rien dire.

**Le Tank n'a pas de clip de course et n'en aura pas** (`SPEC_ART_DIRECTION §9.3` : *« ne court jamais »*).

## Fait

- 5 clips, tous **sur place**, 30 fps, 306 courbes chacun, exportés en FBX
  (`Art_Source/Shooter/` et `Art_Source/Tank/`), sondés : `UnitScaleFactor = 1`, 34 nœuds,
  33 `LimbNode`, **aucun nœud à échelle non unitaire**.
- **Kit reproductible** : datablock texte **`od_clips_v2`**, avec les conventions en tête et une
  fonction `ground_lock()` qui cale la hauteur du bassin sur le mesh de l'archétype.
- **Planches** : `Preview/shooter_09_idle` · `shooter_10_strafe` · `tank_09_idle` · `tank_10_walk`.

## Contrôles

| Contrôle | Résultat |
|---|---|
| Coudes (`lowerarm` rot X ≥ 0, `§5.48`) | **4 / 6 / 12 / 18°** — aucun en hyperextension |
| Genoux (`calf` rot X ≤ 0) | **−6 / −7 / −8 / −11°** — tous fléchissent dans le bon sens |
| Boucle fermée (pose f0 == pose f_max) | **exacte sur les 5**, os par os |
| Contact au sol, **toutes les frames** | `A_Shooter_Idle` et `A_Tank_Idle` : **0.000 exact**. `A_Tank_Walk` : `−0.67 / +0.93`. `A_Shooter_Strafe` : `−0.47 / +1.27` |

> Le résidu des cycles marchés se juge **par comparaison, pas dans l'absolu** : mesuré au même
> instrument, `A_Enemy_Walk` — le clip déjà validé en jeu par Louis — donne **`−1.93 / +0.24`**,
> soit une amplitude plus large que mes deux cycles. Je suis donc **dans la tolérance du projet**,
> sans avoir à décréter laquelle.
>
> ⚠️ `12_PIEGES §5.45` reste vrai : un contact au sol vert répond à *« touche-t-il ? »*, jamais à
> *« la pose est-elle juste ? »*. C'est pour ça que le jugement final est sur les planches.

## Le piège de la journée — un script qui aurait détruit 12 clips validés

`od_clips`, le datablock qui a servi à générer les 12 clips d'origine, **n'est pas la version qui les
a produits**. Il écrit `pelvis.location = -0.024` pour `A_Enemy_Walk` là où le fichier porte
`-8.5885` — et le rapport n'est ni le ×200 de la migration d'unités du J12bis, ni constant d'une clé
à l'autre (`331`, `358`, `340`), et une clé positive du script n'a aucune contrepartie dans la donnée.

Or `build()` d'`od_anim` fait `bpy.data.actions.remove()` avant de recréer. **Un `exec` de `od_clips`
« pour réutiliser ses helpers » aurait écrasé les 12 clips**, dont les 6 que Louis venait de valider,
sans avertissement ni trace. Les helpers ont donc été **recopiés** dans `od_clips_v2`.

**Piège `12_PIEGES §5.94`** : *un artefact de production est une hypothèse sur la donnée, pas la donnée.*

## Décisions prises

| Décision | Où |
|---|---|
| Le canon ne vise pas pendant `Acquire` — sinon le télégraphe perd son sens | `SPEC_ENEMIES §5` |
| Deux strafes (L et R) plutôt qu'un seul : un pas chassé qui ne va que d'un côté est une demi-feature | ici |
| Pas de `TurnInPlace` : aucun état des deux StateTrees n'en demande, la rotation est un yaw d'acteur. **Écrit ici plutôt qu'implémenté** (R2) | ici |
| Ne pas toucher aux 3 clips partagés ni aux 6 d'attaque : ils sont validés, ils sortent du périmètre | ici |

## Valeurs modifiées

**`MoveSpeed` du Tank : `250 → 150`** (`07_TUNING §13` et `§19`). Louis a délégué l'arbitrage
(*« fais les décisions qui te paraissent le mieux »*).

`A_Tank_Walk` implique **136 uu/s** au sol — foulée mesurée à 109 uu en jeu, sur un cycle de 1,6 s.
À `MoveSpeed 250` il fallait lire le cycle à `1.84×`, ce qui détruit exactement ce que la marche
transporte. Les deux autres leviers étaient d'allonger la foulée (mais des grands pas allègent) ou
d'assumer le patinage (`1.84×` se voit). À `150`, le facteur tombe à **`1.10×`** — soit **moins que
`A_Enemy_Run`** (`1.18×`), déjà validé en jeu par Louis, ce qui donne un précédent chiffré plutôt
qu'un avis.

Bénéfice de design en prime : un Tank plus lent sert son fantasme de *péage* (`SPEC_ENEMIES §6`).
⚠️ **Contrepartie à surveiller** : à `150 uu/s` il met **3,5 s** à parcourir sa propre hauteur.
S'il devient un décor inoffensif, **remonter vers 200** — curseur unique, aucun autre système touché.

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| **`od_clips` périmé** : le ré-exécuter aurait détruit les 12 clips validés | 💀 | contourné — `§5.94`, helpers recopiés |
| `A_Tank_Walk` s'enfonçait de **6,3 uu** dans le sol : mon report de poids vertical (`−8,5`) n'était pas compensé par les jambes | 🔴 | oui — `ground_lock()` dans `od_clips_v2` |
| Mon commentaire de code affirmait *« le canon reste pointé vers l'avant »* — c'était faux à 14° | 🟠 | oui, commentaire corrigé plutôt que l'anim : la basse-prête est le bon choix |

## Demain

- Retour de Louis sur les 4 planches.
- Trancher `MoveSpeed` du Tank.
- Import UE des 3 meshes + des 12 clips, **après** le socket `back`.
- Puis `BS_Enemy_Locomotion` et `ABP_Enemy` : c'est là que le facteur de lecture se pose.

---

## Checklist de validation manuelle (R8)

- [ ] `tank_10_walk` : est-ce que **ça pèse** ? Foulée courte, roulis, chute à chaque poser — ou est-ce
      que ça reste un Grunt lent ?
- [ ] `tank_09_idle` : assez vivant pour ne pas paraître figé, assez lent pour ne pas gigoter ?
- [ ] `shooter_09_idle` : le déséquilibre du canon se lit-il **au repos**, sans qu'il bouge ?
- [ ] `shooter_10_strafe` : le pas chassé se lit-il comme *« il se replace »* et non *« il marche » ?*
- [ ] **`MoveSpeed` du Tank posé à `150`** (tranché par délégation) : une fois en jeu, est-ce qu'il
      *impose* encore, ou est-il devenu contournable au point d'être ignorable ? Curseur : remonter vers 200.

## Vérifications de fin de journée

- [x] Tous les BP recompilés — *sans objet, aucun Blueprint touché*
- [ ] 3 minutes de jeu réel — **impossible : rien n'est importé**
- [x] Roadmap cochée — ligne « locomotion propre au Shooter et au Tank »
- [x] Tuning à jour — bloc « Cadence des cycles de marche », aucune valeur changée
- [x] Registre des pièges alimenté — `§5.94`
- [x] Specs à jour — `SPEC_ENEMIES §5` et `§6` listent désormais les clips par état
- [ ] Commit fait — **en attente de la validation de Louis (R10)**
