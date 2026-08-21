# Journal — 2026-08-21 (J12bis) — Réparation d'échelle de `SK_Enemy_Grunt`

**Objectif de départ** : supprimer les deux échelles non unitaires qui empêchent le ragdoll
(`12_PIEGES §5.78`, épilogue du J12) — celle des **os** (~100) et celle du **composant**
(`Enemy_MeshScale = 2`).

**Ce que la journée est devenue**, en 8 manches : réparation d'échelle dans Blender et ré-export
(manche 1), deux réimports ratés dont un causé par ma propre parade (2–3), dimensions repositionnées
et validées en jeu (3–4), ragdoll rallumé puis rendu rigide (5–6), les trois dettes du contrôle de
fin de journée payées le soir même (7), et la notification de score débloquée (8).

> ⚠️ Le fil rouge : **trois correctifs livrés après vérification dans le fichier et jamais dans le
> moteur** (`§5.80`, `§5.84`, puis les limites angulaires du ragdoll). Les trois ont coûté un
> aller-retour à Louis. Une écriture relue n'est pas un comportement mesuré — **le fichier n'est
> pas le jeu**.

---

## Le diagnostic du J12 était faux, et c'est le principal enseignement

Le J12 avait conclu : *« l'échelle ~100 est héritée de l'objet Armature ; correctif =
`Ctrl+A → Apply All Transforms` »*. Première mesure de la session :

```
SKEL_Enemy_Humanoid : arm.scale = (1.0, 1.0, 1.0)
```

**L'objet Armature était déjà à 1.** `Apply All Transforms` n'aurait rien appliqué, et la demi-journée
budgétée y serait passée sans rien changer. Le J12 avait raisonné juste sur le *symptôme* (les os
portent 100) et inventé la *cause*.

La vraie cause, lue dans les octets du FBX livré (`Art_Source/Tools/fbx_probe.py`) :

| | FBX du J12 | attendu |
|---|---|---|
| `UnitScaleFactor` | `1.0` | `100.0` |
| nœud `SKEL_Enemy_Humanoid` (Null) | `Lcl Scaling = (100,100,100)` | `1` |
| nœud `SK_Enemy_Grunt` (Mesh) | `Lcl Scaling = (100,100,100)` | `1` |
| 33 `TransformLink` de clusters de skin | `100.0` | `1.0` |
| 33 `LimbNode` | en **mètres** (`pelvis` = `0.94`) | — |

C'est **`apply_scale_options = 'FBX_SCALE_NONE'`**, le réglage que prescrivait `06_CONVENTIONS §9` :
il pousse le facteur m→cm dans le transform local de *chaque objet* au lieu du `UnitScaleFactor`
global. Sans effet visible sur un static mesh (UE cuit l'échelle du nœud dans les vertices),
**fatal sur un skeletal** : le nœud Armature devient un os et emporte le 100.

Le correctif tient donc en **un mot-clé d'export**, pas en une opération sur le modèle.
Nouveau piège **`§5.80`** ; l'ancienne parade de `§5.78` est barrée et renvoie vers lui.

---

## Fait

### 1. Réglage d'export corrigé — `FBX_SCALE_ALL`

Export de contrôle avant toute modification du modèle, comparé nœud par nœud à l'original :
translations des 33 os **identiques au bit près**, seuls `UnitScaleFactor` (1 → 100) et les deux
`Lcl Scaling` (100 → 1) changent. Le correctif est chirurgical, il ne touche à rien d'autre.

### 2. Modèle mis à sa taille de jeu — ×2

| | avant | après |
|---|---|---|
| Mesh au repos | `28,4 × 70,0 × 180,0 uu` | **`56,8 × 140,0 × 360,0 uu`** |
| Pieds | `Z = 0` | `Z = 0` |
| `Enemy_MeshScale` visé | `2.0` | **`1.0`** |

Taille en jeu **inchangée** : 180 × 2 = 360 = 360 × 1. Rien de ce que Louis a calibré en PIE ne bouge.

Méthode : `head`/`tail` des 33 edit bones ×2 (depuis un instantané, os déconnectés puis reconnectés —
voir `§5.82`), 1012 vertices ×2, et les 36 courbes `pose.bones["pelvis"].location` ×2 (voir `§5.83`).

### 3. Les 7 FBX régénérés et vérifiés

`Art_Source/Tools/fbx_verify.py` compare chaque nouveau fichier à sa version dans git :

```
OK  SK_Enemy_Grunt         unit=100.0 noeuds=35  os_x2_ecart=0.0e+00
OK  A_Enemy_Idle           unit=100.0 noeuds=34  T=102  R/S=201  T_x2_ecart=0.0e+00  R/S_ecart=0.0e+00
OK  A_Enemy_Run            (idem)
OK  A_Enemy_Walk           (idem)
OK  A_Grunt_ChargeWindup   (idem)
OK  A_Grunt_Charge         (idem)
OK  A_Grunt_ChargeRecover  (idem)
RESULTAT GLOBAL : TOUT CONFORME
```

Par clip : **102 courbes de translation exactement ×2**, **201 courbes de rotation/échelle exactement
inchangées**, structure de fichier identique (mêmes nœuds, mêmes compteurs).

### 4. Contrôle indépendant dans Blender

Position **monde de chaque os, sur chaque frame, des 12 actions**, avant et après.
Écart max au `×2` attendu : **0,0001 uu** — l'arrondi de la capture. Les 6 clips Shooter/Tank,
non exportés à ce jour, sont donc eux aussi déjà à l'échelle dans le `.blend`.

---

## Les trois pièges que j'ai commis moi-même

Ils sont dans `12_PIEGES` parce que chacun a produit un résultat *plausible* et *faux*.

| # | Ce que j'ai fait | Ce que la mesure a montré |
|---|---|---|
| `§5.81` | Mesuré les dimensions du mesh sans remettre l'armature au repos | Une **pose de travail résiduelle** (21 os sur 33, sans aucune action assignée) donnait `162 uu` au lieu de `180`. **J'ai ouvert à Louis une fausse contradiction de doc sur cette base** — corrigée dans la foulée, mais elle n'aurait jamais dû être posée |
| `§5.82` | Écrit `head`/`tail` en boucle sur les edit bones | Les 20 os **connectés** ont pris le facteur **deux fois** (ratio 4.007), les 13 isolés une seule (2.000). Poser le `tail` d'un parent déplace le `head` de l'enfant |
| `§5.83` | Supposé que `pose_bone.location` suivait l'échelle des os | Faux : résidu par clip **exactement égal** à l'amplitude de sa courbe de location. J'avais d'abord conclu l'inverse — parce que le bug `§5.82` masquait le signal |

Aucun de ces trois n'aurait été vu par relecture. Les trois ont été tranchés par la même sonde :
**position monde de tous les os × toutes les frames × toutes les actions, ratio attendu vs obtenu.**

---

## Décisions prises

| Décision | Fichier mis à jour |
|---|---|
| `apply_scale_options` passe à `FBX_SCALE_ALL` pour **tout** export, la table distingue désormais static / skeletal / clip d'anim | `06_CONVENTIONS §9` |
| `add_leaf_bones = False` et `object_types` par type d'asset ajoutés à la table (ils étaient implicites, donc indevinables) | `06_CONVENTIONS §9` |
| **Un personnage se modélise à sa taille de jeu**, échelle de composant à 1 | `06_CONVENTIONS §9` |
| La parade « Apply All Transforms » de `§5.78` est barrée, pas supprimée — pour que le prochain agent voie qu'elle a été essayée et pourquoi elle est fausse | `12_PIEGES §5.78` |
| L'outillage de sonde va dans `Art_Source/Tools/` et non `Saved/` : `Saved/` est gitignoré, il aurait disparu | — |

## Valeurs modifiées

Toutes reportées dans **`07_TUNING §19`** (historique des calibrations) :
`Death_RagdollDuration` `0 → 1.5` · `Enemy_MeshScale` `2 → 1` · `Enemy_HeadHitboxRadius` `43 → 86` ·
`Enemy_HeadHitboxHeight` `158 → 316` · `Death_ImpulseFromDamage` `0 → 400 → 900` ·
limites du ragdoll `45°` uniforme → table par articulation ·
`PHYS_Enemy_Grunt` **régénéré** (21 corps en unités d'os -> 16 corps en uu) ·
**6 clés de silhouette** sorties du Blueprint vers `PDA_EnemyData`.
Correction de **doc** sans changement de valeur : `Enemy_CapsuleHalfHeight` annoncé `150`, réel `180`.

---

## ⚠️ Le réimport est manuel *(section écrite en cours de journée — voir les manches 2 à 6 pour la suite réelle)*

**Le réimport dans UE est manuel.** `SkeletalMeshTools.import_file` crée un **nouvel** asset ;
aucun outil MCP ne fait un *reimport en place*. Passer par import + suppression + renommage
casserait toutes les références (`ABP_Enemy`, `PHYS_Enemy_Grunt`, `BP_EnemyBase`, les 6 Grunts posés
dans le sandbox) — c'est exactement ce que `12_PIEGES §3` interdit. **7 clics droits valent mieux
qu'une reconstruction de graphe.**

### La procédure, dans cet ordre

1. Content Browser → `Enemies/Grunt/SK_Enemy_Grunt` → clic droit → ~~**Reimport**~~
   ⚠️ **`Reimport With New File`** — le `Reimport` simple relit une source périmée en sauvegardant
   quand même l'asset (`12_PIEGES §5.86`). C'est ce qui a coûté deux allers-retours ce jour.
2. Idem sur les **6 AnimSequences** (`A_Enemy_Idle/Walk/Run`, `A_Grunt_ChargeWindup/Charge/ChargeRecover`).
3. Sur le mesh, cocher **`Update Skeleton Reference Pose`** : un réimport ne met pas à jour la pose
   de référence du squelette, et le mesh se déforme (`12_PIEGES §5.85`).

### Ce que je ferai ensuite, et qui n'est PAS optionnel

| Asset | Changement | Pourquoi |
|---|---|---|
| `BP_EnemyBase` | `Enemy_MeshScale` **2 → 1** | le mesh porte maintenant sa taille |
| `07_TUNING §13` | `Enemy_HeadHitboxRadius` **22,5 → 45** · `Enemy_HeadHitboxHeight` **165 → 330** | ces valeurs sont **locales** et étaient multipliées par `MeshScale`. Avec `MeshScale = 1`, il faut les doubler pour que l'effet en monde soit identique. **Ne pas le faire = headshot cassé** |
| `PHYS_Enemy_Grunt` | ~~dimensions et centres **×200**~~ | Fait, et **insuffisant** : mettre les corps à l'échelle ne met pas à l'échelle les **repères** des contraintes. Remplacé par une régénération complète (`PHYS_Enemy_Grunt_Auto`, manche 6) |
| `DA_Enemy_Grunt` | `Death_RagdollDuration` **0 → 1.5** | en dernier, une fois le reste vérifié |

`Enemy_CapsuleRadius` (70) et `Enemy_CapsuleHalfHeight` (**180**, la doc disait 150) sont sur la
capsule racine, **pas** sous `MeshScale` : ils ne bougent pas.

---

## Checklist de vérification après réimport (R8)

**Les chiffres, avant de lancer le jeu** — je les relèverai par outil, mais tu peux les voir dans l'éditeur :

- [ ] `SK_Enemy_Grunt` → bounds `boxExtent` doit passer de `(14,2 · 35,0 · 90,0)` à **`(28,4 · 70,0 · 180,0)`**
- [ ] Le squelette a toujours **34 os**, `SKEL_Enemy_Humanoid` en tête (c'est normal, il est neutralisé)
- [ ] Les 6 AnimSequences ont gardé leur durée (61 / 25 / 41 / 21 / 15 / 21 frames à 30 fps)

**En jeu** — le seul juge :

- [ ] Un Grunt fait-il **exactement la même taille qu'hier** ? (c'est le test de tout le travail :
      si la taille change, `Enemy_MeshScale` n'a pas été remis à 1, ou pas au bon endroit)
- [ ] **Tire à l'horizontale dans un Grunt** : ça doit faire **−50** (corps), pas −150.
      Un `−150` = la `HeadHitbox` n'a pas été doublée et pend trop bas
- [ ] **Vise la tête et tire** : `−150`, one-shot. Un `−50` = la `HeadHitbox` est trop haute
- [ ] Les 6 clips tournent-ils normalement ? Regarde surtout le **`Run`** : les pieds glissent-ils,
      les bras passent-ils à travers le torse ? (c'est le test des courbes de location)
- [ ] `ChargeWindup` : le télégraphe se voit-il toujours aussi tôt ?

**Le ragdoll reste coupé** (`Death_RagdollDuration = 0`) tant que les 4 points ci-dessus ne sont pas
verts. On le rallume après, en une valeur, comme au J12.

---

## Manche 2 — le premier réimport a échoué, et ma parade était incomplète

Louis a réimporté les 7 assets. Résultat : mesh **minuscule** dans son éditeur (*« Screen Size 0,076 »*)
mais bien proportionné, et Grunts **gros et déformés** dans le niveau, bras repliés sur la tête.

Mesure immédiate, avant toute hypothèse :

```
SK_Enemy_Grunt.get_bounds -> boxExtent = (0.284, 0.700, 1.800)
attendu                                   (28.4,  70.0,  180.0)
```

**Exactement 1/100.** UE avait lu les mètres du FBX comme des centimètres : il **ignore
`UnitScaleFactor`**. Ma parade du matin (*« pour un skeletal, `FBX_SCALE_ALL` »*) ne faisait que
**déplacer** le facteur des nœuds vers `UnitScaleFactor` — je l'avais vérifiée dans le fichier, pas
dans le moteur. `12_PIEGES §5.80` est corrigé et renvoie vers le nouveau **`§5.84`**.

**La règle, en une phrase : UE 5.8 (Interchange) applique le `Lcl Scaling` des nœuds et ignore le
`UnitScaleFactor`.** Elle explique les deux échecs *et* pourquoi les 48 static meshes n'ont jamais
souffert (`FBX_SCALE_NONE` met le facteur sur le nœud, UE l'applique et le cuit dans les vertices).

Or **Blender ne sait cuire une échelle ni dans les os ni dans les vertices** : ses deux options ne
font que choisir *où* poser le facteur. La seule sortie est donc de rendre les nombres du FBX
directement en uu :

| | avant | après |
|---|---|---|
| `.blend` `unit_settings.scale_length` | `1.0` (1 unité = 1 m) | **`0.01`** (1 unité = 1 uu) |
| donnée stockée | `3.6` | **`360`** |
| affichage viewport | `3,60 m` | `3,60 m` *(inchangé)* |
| FBX `UnitScaleFactor` | `100` | **`1`** |
| FBX `pelvis` | `0.94` | **`188`** |

Ré-export et re-vérification des 7 fichiers contre git, facteur attendu **×200** (m→cm × taille
doublée) : **tout conforme**, écart max `9,9e-05 uu`.

### Le second défaut, distinct : le squelette

Le mesh 100× trop petit n'explique pas des Grunts **gros**. La cause est ailleurs et elle survit au
ré-export : **un `Reimport` ne met pas à jour la pose de référence du Skeleton.** `SKEL_Enemy_Humanoid`
portait encore l'ancienne pose, celle où l'os racine a `scale = 100` — il remultipliait le mesh par
100 et fournissait des offsets incompatibles avec le nouveau skinning. D'où deux fenêtres qui
montraient deux vérités opposées, sans qu'aucune soit en erreur. Nouveau piège **`§5.85`**.

C'est pour ça que le réimport de la manche 3 se fait **avec le dialogue**, pas en `Reimport` direct.

## Manche 3 — le `Reimport` mentait, et les dimensions sont posées

Après le second ré-export, réimport : mesh et squelette **corrects** (`Scale = 1` sur l'os racine,
`Approx Size 57×140×360`), mais les 6 anims **100× trop grandes en PIE seulement**.

L'écart entre les deux mondes était le diagnostic : l'éditeur d'asset montre la **pose de
référence**, PIE joue les **données**. Et `fbx_probe` prouvait que les 6 fichiers étaient sains —
`UnitScaleFactor = 1`, `|S|max = 1.0000` sur **toutes** les courbes d'échelle. Le ×100 n'était donc
dans aucun fichier : il était introduit par l'import.

**`Reimport` relisait une source périmée en sauvegardant quand même l'asset** — donc `mtime` et
`git status`, les deux témoins habituels, confirmaient un réimport qui n'avait pas eu lieu.
`Reimport With New File` en désignant les mêmes fichiers : correct du premier coup. Piège **`§5.86`**.

### Où vivaient vraiment les dimensions

`set_properties` sur la `HeadHitbox` d'un acteur posé : `true`, relu **inchangé**. Ce n'était pas
`§5.77` — c'est **`BP_EnemyBase.ApplyEnemyVisuals`**, appelée par le Construction Script, qui repose
tout en dur. D'où aussi le mystère des Blueprints « vides » (capsule `88/34`, mesh `scale 1`) alors
que les acteurs posés portaient la vraie calibration. Piège **`§5.87`**.

Bénéfice inattendu : une valeur pilotée par le Construction Script **échappe à `§5.75`** — modifier
le graphe a atteint les 6 Grunts du sandbox d'un coup, sans les reposer.

Modifié par `find_nodes` + `set_pin_value` sur les littéraux (pas de `write_graph_dsl` : le graphe
contient des accesseurs de variables, `§5.71`) :

| | avant | après | effet en monde |
|---|---|---|---|
| `SetRelativeScale3D` mesh | `2.0` | **`1.0`** | 360 uu → 360 uu, **inchangé** |
| `SetSphereRadius` HeadHitbox | `43.0` | **`86.0`** | 86 uu, **inchangé** |
| `SetRelativeLocation` HeadHitbox `.Z` | `158.0` | **`316.0`** | 316 uu au-dessus des pieds, **inchangé** |

Contrôle sur `BP_Enemy_Grunt_C_4` (posé à `Z 87`) : bounds `−93,5 → 309`, soit pieds à `Z−180` et
sommet de hitbox à `Z+222` — la géométrie monde de la veille, au uu près. Sauvegardé et vérifié sur
disque à 17:13:00.

`07_TUNING §13` est corrigé : il annonçait `MeshScale 2.0`, `HeadHitboxRadius 22.5`,
`HeadHitboxHeight 165` et `CapsuleHalfHeight 150`. **Les quatre étaient faux** — le graphe disait
`2.0 / 43 / 158 / 180`. La doc avait dérivé du code, et le §13 porte désormais la mention que ces
valeurs sont des **littéraux de Blueprint** (entorse à R3, constatée et non corrigée).

## Manche 4 — validé en jeu, physique remise à l'échelle, ragdoll rallumé

**Louis confirme : taille identique, headshot juste, les 6 clips tournent.** Les trois points qui
faisaient l'objet du travail sont validés manche en main (R8).

### `PHYS_Enemy_Grunt` — ×200, mesuré avant d'appliquer

Le facteur n'a pas été appliqué de confiance. Relevé d'abord : `pelvis` portait
`radius 0.14`, `length 0.10` en cm bone-local — microscopique, comme prévu. Dérivation :

```
avant : 0.14 (bone) x 100 (echelle d'os) x 2 (echelle de composant) = 28 uu monde
apres : valeur x 1 x 1                                              = 28 uu monde
                                                     => facteur 200
```

Appliqué en un script (`ProgrammaticToolset`) sur **21 corps / 21 capsules**, centres compris,
rotations intactes — puis **relu corps par corps** dans le même script : **0 écart**.

| Corps | avant | après |
|---|---|---|
| `pelvis` | `r 0.14 / len 0.10` | **`r 28 / len 20`** |
| `head` | `r 0.10` | **`r 20 / len 12`** |
| `thigh_r` | `r 0.085` | **`r 17 / len 48`** |

**20 contraintes intactes**, chaîne complète vérifiée (y compris les bras rebranchés sur `spine_05`
après retrait des clavicules). Modes de simulation des corps inchangés.

`Death_RagdollDuration` : **0 → 1.5**. `Death_DissolveDuration` inchangé à `0.5`.
Sauvé et relu sur disque à 17:21:12 ; le pointeur LFS de `DA_Enemy_Grunt` **grandit**
(3892 → 4049 octets), donc pas de perte de contenu (`§5.69`).

## Manche 5 — rigidité du ragdoll et impulse de mort

Retour de Louis sur le premier ragdoll jouable : *« mieux qu'à l'heure, sauf que le corps se collapse
sur lui-même d'un seul coup, ça devient un amas de bras et de jambes »*. Plus une demande :
un petit recul à la mort au laser.

### Rigidité — deux causes, mesurées

| Constat | Lecture |
|---|---|
| 18 contraintes à `Limited/45°` **sur les trois axes** | 45° de flexion latérale **et** de torsion sur un coude ou un genou : c'est ce qui rend les membres difformes |
| **`upperarm_l` et `upperarm_r` en `Free`** | Les deux épaules rebranchées sur `spine_05` au J12 après retrait des clavicules **n'ont jamais reçu de limites**. D'où l'amas de bras |

Limites reposées **par type d'articulation** (table dans `07_TUNING §13`), les 20 contraintes en
`Limited` sur les trois axes, relues une à une : **0 écart**. Aucun axe en `Locked` — verrouiller
demanderait de connaître l'orientation du repère de chaque contrainte, que l'outillage n'expose pas ;
un `Locked` sur le mauvais axe donnerait un membre raide **dans la mauvaise direction**.

### Impulse de mort — `Death_ImpulseFromDamage = 400 uu/s`

Nouvelle fonction **`BP_EnemyBase.ApplyDeathImpulse(DamageInfo)`**, appelée par `Die()` juste après
`SetAllPhysicsLinearVelocity`, sous la même garde `Death_RagdollDuration > 0`.
Direction : **`-HitNormal`** de `S_DamageInfo` — la normale pointe vers le tireur, donc son opposé
pousse le corps *loin* de lui, quel que soit l'angle de tir.

**Pas de test du type de dégât, et c'est volontaire** : l'effet se sélectionne tout seul. Sur un kill
melee `DeathVelocity` vaut déjà des milliers d'uu/s et 400 est négligeable ; sur un kill laser
`DeathVelocity ≈ 0` et 400 domine. Un `Switch` sur `E_DamageType` aurait été du code en plus pour
le même résultat.

Méthode, et les quatre contrôles qui l'ont validée :

1. Fonction écrite en DSL dans un graphe **neuf** (rien à détruire si c'est à refaire), puis appel
   **inséré** dans `Die` par `create_node` + `break_pins` + `connect_pins` (`§2.34`), jamais par
   réécriture de `Die` — il contient des accesseurs de variables non round-trippables (`§5.71`).
2. **Accesseur sondé avant écriture** : `DeathImpulseFromDamage` s'écrit
   `Class|PDAEnemyData|GetDeathImpulsefromDamage` — `from` en minuscules, piège `§5.71` exactement.
3. **Vérifié aux pins et pas au DSL relu** : le lecteur affichait
   `(.x (Utilities|Struct|BreakSDamageInfo DamageInfo))` trois fois, ce qui laissait craindre trois
   nœuds et un branchement sur `HitLocation`. Les pins disent : **un seul** `BreakSDamageInfo`, et les
   trois `BreakVector` prennent bien **`HitNormal`** (sortie 3, pas 2).
4. **`§5.76` respecté** : arithmétique en `float*float` / `float-float` pur, vecteur reconstruit par
   `MakeVector`. Le `vector+vector` final a bien des pins **Vector** aux deux entrées, vérifié.

Recomptage : `Die` passe de **33 à 34 nœuds** (+1 exactement). Échafaudage `ZZ_ProbeTmp` supprimé et
son absence prouvée par relecture de la liste des graphes.

### Une fausse alerte, tracée jusqu'au bout

`git diff` signalait un pointeur LFS en **baisse** — `BP_Enemy_Grunt.uasset`, `37701 → 37169` octets,
le signal de perte de `§5.69`. Vérification : son `mtime` est **13:53:05**, soit bien avant ma
première écriture UE (17:13). La perte est **antérieure à cette session**. Contenu relu : sous-classe
fine, `UserConstructionScript` et `EventGraph` qui délèguent au parent, 7 composants hérités,
0 variable — cohérent, rien ne manque. **Signalé plutôt que passé sous silence.**

## Manche 6 — le ragdoll est validé, et ma correction de rigidité n'y était pour rien

Retour après la pose des limites angulaires : **« je ne vois encore aucun changement »**. Les limites
étaient pourtant sur le disque (`PHYS` sauvé à 17:30:34, relu à `Limited/10–50`). **Donc je réglais
le mauvais paramètre** — l'information la plus utile de la manche.

« En boule d'un coup » n'est pas une chute, c'est une **convergence vers un point**. `SetConstraintLimits`
ne touche **que les angles** : j'avais mis les *corps* à ×200, mais les **repères** des contraintes —
où chaque articulation est ancrée sur son parent — étaient restés à l'échelle d'avant, à 1/200ᵉ de la
bonne distance. Tout se repliait sur l'origine.

**Je ne pouvais pas lire ces repères par outil**, donc c'était une hypothèse, pas un diagnostic.
Plutôt que de faire tester un pari (l'erreur du J12, trois fois), j'ai mesuré autre chose :

```
CreateFromMesh sur le squelette repare -> 16 corps, 11 RAYONS DISTINCTS
   bassin 16,4 · spine_04 36,3 · bras 11,7 · avant-bras 13,0
Au J12, la meme generation rendait 0.505 sur les 34 os (valeur plancher)
```

**C'est la preuve que la réparation d'échelle a porté** : ce qui était impossible au J12 remarche.
Et un asset généré a, par construction, des corps **et** des repères cohérents entre eux — ça
contourne l'hypothèse au lieu de parier dessus.

`PHYS_Enemy_Grunt_Auto` : 16 corps, 15 contraintes, limites par articulation, assigné au mesh.
Chaînes de membres plus courtes (3 segments au lieu de 5) — mécaniquement moins de flottement.
L'ancien `PHYS_Enemy_Grunt` **n'a pas été supprimé**, il reste comme filet.

**Validé par Louis** : *« c'est parfait !! tout fonctionne parfaitement au niveau du ragdoll, j'adore »*.
`Death_ImpulseFromDamage` monté de `400` à `900` dans la foulée (*« tu peux en rajouter un peu plus »*).

### La leçon de la journée, en une ligne

Trois fois aujourd'hui j'ai livré un correctif **vérifié dans le fichier et jamais dans le moteur**
(`§5.80`, `§5.84`, puis les limites angulaires). Les trois ont coûté un aller-retour à Louis.
**Une écriture relue n'est pas un comportement mesuré** — c'est R12, et le fichier n'est pas le jeu.

## Manche 7 — les trois dettes signalées, payées le soir même

Louis a demandé de corriger les trois points du contrôle de fin de journée avant le commit.

### 1. Entorse R3 — les dimensions sortent du Blueprint

6 clés ajoutées à `PDA_EnemyData`, catégorie **`Silhouette`**, `Instance Editable` :
`CapsuleRadius` `70` · `CapsuleHalfHeight` `180` · `MeshScale` `1` · `MeshOffsetZ` `−180` ·
`HeadHitboxRadius` `86` · `HeadHitboxHeight` `316`. Elles sont **per-archétype** : le Shooter et
le Tank auront les leurs sans toucher au code.

`ApplyEnemyVisuals` recâblé par `find_nodes` + `create_node` + `connect_pins` — 6 getters,
8 connexions, **27 → 33 nœuds** (+6 exactement), aucun échec.

**Deux contrôles, parce qu'un seul ne suffisait pas :**

1. *Non-régression* — les 6 Grunts posés lisent exactement les mêmes valeurs qu'avant :
   `70 / 180 / 1 / −180 / 86 / 316`, **zéro écart**.
2. *Le câblage passe-t-il vraiment par le DataAsset ?* Le DSL relu affichait
   `Class|CapsuleCollision|GetCapsuleRadius` — l'artefact `§5.72` — ce qui pouvait aussi être un
   getter **du composant capsule**, donc circulaire. Sonde : `capsuleRadius = 71` sur le DataAsset
   → l'acteur lit toujours `70`. **Faux négatif** : changer un DataAsset ne relance pas le
   Construction Script. Refait avec une recompilation entre les deux → l'acteur lit **`71`**,
   puis **`70`** après restauration. Câblage prouvé. `§5.87` complété de ce piège de sonde.

### 2. Contradiction de doc — dans le rituel lui-même

`.claude/commands/fin-de-journee.md` envoyait le tuning vers `§18` (« Run & vies ») au lieu de
`§19` (« Historique des calibrations »). Corrigé, avec la mise en garde explicite. Ajouté aussi :
**si un journal existe déjà pour la journée, le compléter au lieu d'en créer un second** — et le
relire en entier, parce que ses sections écrites en cours de route sont souvent devenues fausses.
C'est exactement ce qui s'était passé aujourd'hui.

### 3. Assets hors convention — un seul Physics Asset

L'ancien `PHYS_Enemy_Grunt` (21 corps en unités d'os) supprimé après vérification qu'il n'était
**référencé par rien**, et `PHYS_Enemy_Grunt_Auto` renommé `PHYS_Enemy_Grunt`. Contrôle après
renommage : 16 corps, 15 contraintes, `pelvis r 16.42`, limite d'épaule `50°`, et le mesh pointe
bien dessus. Échafaudage `ZZ_Probe2` retiré, absence prouvée par relecture des graphes.

Garder l'ancien aurait laissé croire au prochain agent que les valeurs de physique de ce projet
se saisissent en unités d'os. C'était vrai une journée.

## Manche 8 — la notification de score, débloquée

Les 3 gestes manuels du J12 ont été faits par Louis. Revérifiés avant de les lui demander, plutôt
que repris de confiance du journal de la veille :

```
add_function_param -> Unknown type "E_StyleEvent".
   Supported: bool, int, float, byte, name, string, text, Vector, Rotator,
              Transform, Vector2D, LinearColor
```

Et `create` prend une **classe** : une Blueprint Interface n'en est pas une, c'est un `UBlueprint`
avec un drapeau — il n'y a rien à lui passer. Aucun outil n'implémente une interface non plus.
Blocages **structurels**, pas des oublis. ⚠️ Je n'ai **pas** sondé `create` avec une classe au
hasard : une classe invalide fige l'éditeur et tue la connexion MCP.

### Le chemin

```
Die(DamageInfo) -> NotifyKillScore(DamageInfo)
     Break S_DamageInfo -> Type -> Switch on E_DamageType (7 sorties, toutes branchées)
        LaserHeadshot -> Headshot · Melee -> MeleeKill · WallSlam -> WallSlamKill · reste -> Kill
     -> NotifyScoreEvent(EventType, ScorePoints = ScoreBase, Source = self) vers GetGameState
GS_Overdrive : Event NotifyScoreEvent -> AddKillScore(ScorePoints)
```

14 nœuds, **un seul** `BreakSDamageInfo` partagé, les deux Blueprints compilent en
`warnings_as_errors`.

### Le piège qui aurait tout faussé en silence

Le pin `EventType` accepte `"Headshot"` **sans erreur** et stocke `NewEnumerator0`, c'est-à-dire
`Kill`. Tous les kills auraient été comptés pareil, avec un graphe qui se relit parfaitement.
Seuls les noms internes `NewEnumeratorN` fonctionnent — piège **`§5.89`**.

Restait à savoir si `NewEnumerator1` est bien `Headshot`. **Aucun outil ne donne cet appariement**,
et ma tentative de le lire dans le `.uasset` a rendu un résultat manifestement faux (tous les
libellés appariés au même index) : les libellés sont dans une `DisplayNameMap` indexée, pas inline.
J'ai arrêté là plutôt que de livrer une déduction — c'était la troisième occasion de la journée.

**La sonde a fait vérifier ça par le jeu** : `EnumToString(EventType)` sur un `PrintString`
temporaire, et Louis a produit les 4 types de kill. Les 4 libellés sont sortis justes.
Échafaudage retiré, prouvé par recomptage : `6 → 4` nœuds, chaîne intacte.

### Ce qui reste nu, volontairement

`EventType` est **transporté mais pas consommé** : `GS_Overdrive` n'a que `TotalScore`, `KillCount`
et `AddKillScore`. Le multiplicateur de style de `§14` n'existe pas encore. Construire le point
d'accroche sans le système est le bon ordre ; construire le système ce soir aurait été sortir du
scope (R2).

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| Diagnostic du J12 faux : l'échelle venait de l'export, pas de l'Armature | 💀 | oui — `§5.80`, et `§5.78` corrigé |
| Pose résiduelle → dimensions fausses de 10 %, fausse contradiction de doc annoncée à Louis | 🔴 | oui — `§5.81` |
| Mise à l'échelle des edit bones connectés appliquée deux fois | 🔴 | oui — `§5.82` |
| Courbes `.location` non mises à l'échelle, puis conclusion inverse tirée sous l'effet du bug précédent | 🟠 | oui — `§5.83` |
| `fbx_verify.py` indexait les courbes par ID FBX, qui change à chaque export → 6 faux échecs | 🟠 | oui, dans l'outil |
| **Parade `§5.80` incomplète : `FBX_SCALE_ALL` déplace le facteur sans le supprimer, mesh importé 100× trop petit.** Vérifiée dans le fichier, jamais dans le moteur | 💀 | oui — `§5.84` |
| Pose de référence du Skeleton non mise à jour par `Reimport` → Grunts gros et déformés | 🔴 | oui — `§5.85`, réimport avec dialogue |
| `fbx_verify.py` : tolérance absolue `1e-6` calibrée pour des valeurs ~1, appliquée à des valeurs ~200 → 6 faux échecs à `9e-05` | 🟠 | oui, tolérance passée à `1e-3` uu |
| **`Reimport` relit une source périmée et sauve quand même** : `mtime` et `git status` confirment un réimport qui n'a pas eu lieu | 💀 | oui — `§5.86`, `Reimport With New File` |
| Écriture sur acteur posé annulée par le Construction Script, `set_properties` renvoyant `true` | 🔴 | oui — `§5.87` |
| **`07_TUNING §13` mentait sur 4 valeurs sur 5** : la doc avait dérivé des littéraux du Blueprint | 🟠 | oui, §13 réécrit d'après le graphe |
| **Un pin d'enum accepte un libellé lisible sans erreur et stocke l'index 0** — tous les kills auraient été comptés `Kill` | 💀 | oui — `§5.89`, vérifié en jeu |
| Ajouter un paramètre à une fonction laisse les nœuds d'appel périmés (`Could not find a pin for the parameter`) | 🟠 | oui — `§5.88` |
| **Limites angulaires posées, écrites, relues — et sans aucun effet.** Je réglais les angles alors que le problème était les **repères** des contraintes, restés à l'ancienne échelle | 🔴 | contourné : Physics Asset régénéré, cohérent par construction |

## Demain

- **Reprendre le J12 là où il s'était arrêté** : `BPI_ScoreEvent` (3 gestes manuels bloquants,
  cf. journal du J12) et l'activation par distance via `BP_LevelManager`.
- ~~Dette R3 sur les dimensions de l'ennemi~~ — **payée le soir même** (manche 7).
- ~~Deux Physics Assets coexistent~~ — **réglé** : un seul, `PHYS_Enemy_Grunt`.
- Au J13 : exporter les 6 clips Shooter/Tank, **déjà à l'échelle dans le `.blend`** mais jamais sortis.

---

## Vérifications de fin de journée

- [x] Tous les BP recompilés, zéro warning — `BP_EnemyBase` recompilé après `set_pin_value`
- [x] 3 minutes de jeu réel — taille, headshot et animations **validés par Louis**
- [ ] Roadmap cochée — *rien à cocher, c'est de la dette du J12*
- [x] Tuning à jour — `§13` réécrit d'après le graphe (4 valeurs sur 5 étaient fausses)
- [x] **Ragdoll rallumé et retesté une fois** — retour : trop mou, corrigé (manche 5)
- [x] **Rigidité + impulse validés** — *« c'est parfait, j'adore »*
- [x] **Les 3 points du contrôle de fin de journée corrigés** avant commit, sur demande de Louis
- [ ] Commit fait — **message proposé, en attente de l'accord de Louis (R10)**

---

## Checklist de test du ragdoll (R8) — ✅ passée le 2026-08-21

Le ragdoll n'a **jamais** tourné correctement sur ce projet : il a été coupé au J12 avant d'avoir
pu être jugé. Ce qui suit est donc un premier essai, pas une non-régression.

- [ ] Tuer un Grunt **debout, au laser** : le corps s'effondre-t-il de façon crédible, ou plie-t-il
      dans un sens impossible ?
- [ ] Tuer un Grunt **en plein vol de melee**, contre un mur : le corps **continue-t-il sa
      trajectoire** et s'écrase, ou s'arrête-t-il net ? *(test de `DeathVelocity`)*
- [ ] Le cadavre **reste-t-il au sol**, ou s'enfonce-t-il / flotte-t-il ? *(c'était le symptôme du
      J12 — s'il revient, la dette d'échelle n'était pas la seule cause)*
- [ ] Courir **à travers** un cadavre à pleine vitesse : ça ne doit rien faire du tout
- [ ] **Tirer à travers** un cadavre : le tir doit passer
- [ ] Le dissolve enchaîne-t-il bien après les 1.5 s ?

**Le curseur si ça cloche** : `Death_RagdollDuration` dans `DA_Enemy_Grunt`, catégorie `Death`.
`0` supprime le ragdoll et rend le comportement d'hier, en une valeur.
