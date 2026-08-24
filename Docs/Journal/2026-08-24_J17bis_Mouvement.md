# 2026-08-24 — J17bis : trois correctifs de mouvement, dont un vieux de deux semaines

> Suite du J17, après que Louis a repris le level design lui-même.
> Trois retours manche en main, trois correctifs, **tous validés** : *« ok c'est good »*.
> Branche `feat/j17-combat-sections`.

---

## 1. Le wall jump gonflait la vitesse — et `D48` disait le contraire du code

**Retour** : *« le boost de vitesse en sortie de wall ride est un peu trop abusé, si on enchaîne
3 sauts on est à 3500 uu/s hyper simplement. »*

Lecture du graphe de `TryWallJump` :

```
V_xy = normalize(regard aplati ⊥ mur) × (RideSpeed + ForwardBoost)
     + WallNormal × AwayVelocity
```

Le regard est **projeté hors de la normale** avant normalisation : les deux termes sont
**orthogonaux**, donc les normes s'ajoutent **en quadrature**.

```
V_sortie = √( (RideSpeed + ForwardBoost)² + AwayVelocity² )
```

**`SPEC_MOVEMENT D48` annonce « norme conservée, direction libre ». Le code ne conserve rien** :
il ajoute 1000 uu/s perpendiculairement à chaque saut.

### La première passe a raté, et c'est instructif

J'ai baissé `ForwardBoost` 300 → 100. Louis : *« je sors encore à 3200. »*
**J'avais baissé la mauvaise clé** — même avec le boost à **zéro**, `Away = 1000` produisait
encore +748 uu/s sur 4 sauts. La clé dominante était la poussée latérale, pas le boost.

| Depuis 2300 uu/s | saut 1 | saut 2 | saut 3 | saut 4 | gain |
|---|---|---|---|---|---|
| `Fwd 300 / Away 1000` (avant) | 2600 | 2879 | 3143 | **3393** | +1093 |
| `Fwd 100 / Away 1000` (1ʳᵉ passe) | 2508 | 2700 | 2879 | **3048** | +748 |
| **`Fwd 0 / Away 700`** (retenu) | 2404 | 2504 | 2600 | **2693** | **+393** |

### Effet de bord mesuré, signalé avant le test

`AwayVelocity` pilote aussi la **portée latérale** : `Away × t_air_wj (1.02 s)`, soit **1020 uu à
1000, 714 à 700**. L'écartement de référence des couloirs de wall ride est **1000 uu**
(`07_TUNING §17`), calé précisément sur `Away = 1000` : **un couloir de 1000 ne se traverse plus
en un saut.** Le level design de Louis ayant changé, la question lui appartient.

📌 **Le correctif propre reste une correction de graphe** : renormaliser à `RideSpeed + Fwd` après
l'addition annulerait le gain **totalement** tout en conservant **92 %** de la poussée latérale
(917 uu au lieu de 1000) — strictement meilleur sur les deux axes. Non fait : Louis a demandé de
réduire, pas de supprimer, et c'est du code validé au J6.

**`WallRide_SameWallCooldown`** : `0.6 → 0.3` puis **retour à `0.6`** le jour même, sur retour
(*« c'est un peu abusé, remets comme c'était »*).

---

## 2. Les pentes donnaient 5000+ — exponentielle inversée

**Retour** : *« si une slope est trop longue la speed est bcp trop forte, j'atteins 5000+ juste en
glissant […] j'aimerais faire de longues glissades sans que la speed excède une certaine vitesse,
au-delà de 3500 ça fait tendu. »*

L'accélération de pente était **constante** : sur une pente longue, rien ne l'arrêtait avant
`Speed_HardCap` (6000). Correctif dans `SlideStep` **et** `CrouchStep` :

```
accel = Slide_SlopeAccelBonus × dt × MapRangeClamped(v, 0..Target, 1..0)
      = Slide_SlopeAccelBonus × dt × clamp(1 − v/Target, 0, 1)
```

Soit `dv/dt = a·sinθ·(1 − v/T)` → `v(t) = T − (T − v₀)·e^(−t/τ)`, `τ = T/(a·sinθ)`.
**Exactement l'exponentielle inversée demandée** : la vitesse tend vers 3500 sans jamais la
dépasser, quelles que soient la longueur et l'inclinaison.

| Pente à 30°, depuis 2000 uu/s | 2 s | 4 s | 8 s | ∞ |
|---|---|---|---|---|
| avant | 3800 | 5600 | **6000** (hard cap) | 6000 |
| après (τ = 3.9 s) | 2600 | 2960 | 3300 | **3500** |

`MapRangeClamped` fait tout le facteur en **un nœud** — 3 nœuds greffés par fonction, aucune
réécriture (`write_graph_dsl` est additif, `§5.152`). **Rien d'autre n'a été touché** : friction,
fenêtre de conservation et son réarmement (`D24`/`D27`), virage angulaire (`D26`), cap lissé
(`D53`), plancher `bForcedSlide`. Sous la cible, le slide est identique à sa version validée au J4.

### Le PIE a rattrapé une régression pire que le bug

Défaut écrit **et relu correct sur le CDO** de `BPC_Slide` : 3500. Composant vivant en PIE : **0**.
Le template `Slide_GEN_VARIABLE` de `BP_PlayerCharacter` avait été sérialisé avant que la variable
n'existe et **écrase le CDO**. Avec `T = 0`, `MapRangeClamped` renvoie 0 en permanence :
**l'accélération de pente aurait été purement supprimée.** Consigné en `§5.162`.

📌 **Écart à R3 assumé** : la clé vit en `Instance Editable` sur `BPC_Slide`, pas dans
`DA_Movement_Default` — une variable ajoutée à `PDA_MovementData` par outil n'est pas exposée en
lecture depuis un autre Blueprint (`§5.161`). La clé morte créée au passage a été **retirée** du
DataAsset : une clé que personne ne lit est le piège `D40`.

---

## 3. « Des fois ça n'agrippe pas » — un bug déjà corrigé, sur l'autre moitié du système

**Retour** : *« quand j'enchaîne les murs, à un moment ou à une certaine vitesse je n'agrippe pas,
je ne comprends pas. »* Puis, après un test dirigé : *« ça se produit quand j'incline ma caméra à
environ 40° mais que j'ai une speed conséquente ; plus je regarde le mur moins je l'accroche à
grande vitesse. »*

`bUseControllerRotationYaw = true` → l'acteur tourne avec la caméra → **`GetActorRightVector` est
la droite du regard.** `DetectWall` traçait donc perpendiculairement à **où Louis regardait**, pas
sur son côté physique.

```
pénétration utile = (rayon + portée)·cos θ − rayon = 112·cos θ − 42
```

| Regard | Portée utile |
|---|---|
| droit devant | **70 uu** |
| 40° | **44 uu** |
| 60° | **14 uu** |
| 70° | **négative — n'accroche jamais** |

Et la vitesse achève : la trace ne tourne que toutes les `WallRide_TraceInterval` (0.03 s), donc
plus on va vite moins on passe de temps dans cette bande amincie. **Un seul défaut, deux
symptômes** — c'est pourquoi il paraissait incompréhensible.

> **C'est le jumeau exact d'un bug déjà corrigé.** Au **J8quater**, `ConfirmWall` — la trace de
> **maintien** — traçait le long de `GetActorRightVector` et décrochait Louis dès qu'il tournait la
> tête. Corrigé, consigné `§6.21`. **Personne n'a regardé `DetectWall`**, qui porte la même ligne,
> écrite le même jour, avec la même erreur. Il a survécu deux semaines.

**Correctif** : `right = CrossProduct(Up, Normalize2D(Velocity))` — la perpendiculaire à la
**trajectoire**. La portée redevient 70 uu constants quel que soit le regard ; les deux traces
`+right` / `−right` et `WallSide` sont inchangées.

**Balayage des 4 composants de mouvement** (le corollaire que `§6.33` impose désormais) :
`BPC_Slide.SlideStep`/`InitSlideHeading` et `BPC_Dash.EndDash` utilisent bien les vecteurs de
l'acteur, mais **uniquement en repli quand la vitesse est nulle** — c'est correct.

### 🔴 ANNULÉ le jour même — le correctif a dégradé le jeu

> *« euh là le wall ride c'est pire qu'avant, je me décroche encore plus en regardant moins le mur,
> c'est n'importe quoi. Corrige-moi ça de suite, ou si tu ne sais pas le corriger, alors remets
> comme avant, mais ne me laisse pas ça comme ça. »*

**Restauré à l'identique** (commit `14b668b`), vérifié par relecture du graphe : `GetActorRightVector`
rebranché, les 3 nœuds ajoutés supprimés, zéro orphelin, structure identique à l'original.
`WallJump` et plafond de pente **non touchés** — ils vivent ailleurs.

**Mon erreur d'analyse, et elle est nette : Louis parlait de DÉCROCHAGE, j'ai corrigé l'ACCROCHAGE.**
Ce sont deux chemins de code distincts — `DetectWall` acquiert, `CheckDetachInput` relâche
(`LookAway`, 90°, **immédiat**, `D56`). Deux mécanismes plausibles, **aucun mesuré, donc aucun
retenu** :

1. l'acquisition devenait permissive au regard alors que le décrochage **punit toujours** de
   regarder ailleurs → on s'accrochait pour se faire lâcher aussitôt ;
2. `Normalize2D` ne rend peut-être pas un vecteur **unitaire** en chute, ce qui **raccourcirait** la
   trace au lieu de l'allonger — l'inverse de l'effet voulu, et pire à grande vitesse.

**Le vrai manquement est de méthode.** `R12` impose la sonde avant le correctif ; j'ai livré deux
passes d'affilée sur une lecture de graphe, dont une qui a dégradé un système validé. Le défaut
d'origine est **toujours là** et reste à traiter — avec une sonde qui affiche les 4 conditions
d'`IsValidWall`, une manche de Louis, et un chiffre. Pas une troisième lecture.

---

## Pièges consignés

| | |
|---|---|
| `§5.158` | `AssetTools.move` rend `False` sans erreur sur un `.umap` ; `duplicate` marche |
| `§5.159` | une pièce de rattrapage plus longue que la marge rebouche le gap qu'elle sert |
| `§5.160` | un mur d'encadrement doit être parallèle à la course ; sonder une porte par une **coupe** |
| `§5.161` | une variable ajoutée par outil n'est pas lisible depuis un autre Blueprint |
| `§5.162` | une variable neuve vaut 0 sur le template du composant, même si le CDO est bon |
| `§6.33` | corriger une trace sans corriger ses jumelles laisse le bug sur l'autre moitié ⚠️ *le correctif qui l'a motivé a été annulé — voir §3* |

## Valeurs modifiées

| Clé | Avant | Après |
|---|---|---|
| `WallJump_ForwardBoost` | 300 | **0** (INACTIVE) |
| `WallJump_AwayVelocity` | 1000 | **700** |
| `WallRide_SameWallCooldown` | 0.6 | 0.3 → **0.6** (inchangée au final) |
| `Slide_SlopeSpeedTarget` | — | **3500** (clé neuve) |

## Ce qui reste ouvert

- **La renormalisation du wall jump** (gain strictement nul + 92 % de poussée conservée) —
  proposée, non faite, en attente de Louis.
- **`WallRide_DetectDistance` = 70** : la détection est devenue plus permissive à regard tourné.
  Si Louis s'agrippe à des murs qu'il ne voulait pas, c'est le levier.
- **L'écartement de référence de 1000 uu** (`§17`) n'est plus traversable en un wall jump depuis
  que `AwayVelocity` vaut 700. À rejuger avec le level design de Louis.

---

## 4. Le Tank — et pourquoi il a coûté moins cher que prévu

Louis : *« passe maintenant sur les dernières tâches du J17, y'avait le Tank à importer et tout
câbler correctement ! »*

### Lire l'architecture avant d'écrire a divisé le travail par dix

`SPEC_ENEMIES §6` annonce **« Décision : StateTree `ST_Enemy_Tank` (4 états) »**. En lisant le code
plutôt que la spec, trois faits ont changé le plan :

| Ce que j'ai lu | Conséquence |
|---|---|
| `BP_EnemyBase.UpdateAI` est une **FSM générique** `Advance → Windup → Attack → Recover`, pilotée entièrement par le DataAsset | aucun StateTree à écrire |
| `BP_Enemy_Grunt` et `_Shooter` n'ont **aucune logique propre** — 5 overrides hérités et un `EnemyData` | le Tank est un DataAsset, pas un Blueprint |
| `TickAttack` en corps-à-corps fait déjà un `SphereTrace` de rayon `CapsuleRadius + 55` **centré sur l'ennemi** | **le `Slam` AoE existait déjà** : rayon **150 uu** à `CapsuleRadius = 95` |

Les deux assets ont donc été **dupliqués du Grunt** — même famille corps-à-corps — puis retunés.
Script : `Saved/j17_tank.py`.

### Ce qui a été mesuré

- **30/30 clés relues conformes** après écriture du DataAsset.
- Silhouette appliquée par le Construction Script et **relevée sur l'acteur posé**, pas sur le CDO :
  capsule `259 / 95`, mesh `SK_Enemy_Tank` échelle **1.44**, offset `−259`, hitbox tête `86 @ Z 316`.
  Toutes conformes à la section « Silhouette du Tank » de `07_TUNING §13`, mesurée au J12bis.
- **En PIE** : `MaxHealth 400`, `MaxWalkSpeed 150`, état `Dormant` hors des 3500 uu de détection.

### Deux clés mortes de plus au registre

- 🔴 **`ArchetypeIndex` : mon diagnostic était FAUX, et je le corrige le jour même.** J'avais
  balayé les 20 graphes de `BP_EnemyBase`, conclu « clé morte », et publié ça. Elle est lue par
  **`ABP_Enemy`** : `AnimState = f(EnemyState) + 3 × ArchetypeIndex` — Grunt `1/2/3`,
  Shooter `4/5/6`, **Tank `7/8/9`**. Renseigner `2` était indispensable.
  **Leçon : « personne ne lit cette clé » se prouve sur TOUS les Blueprints du projet, pas sur
  celui qu'on a sous les yeux.** Un `get_dependencies` ou un balayage global, jamais un seul asset.
- **`SPEC_ENEMIES §6` décrit un `WeakPointHitbox` qui n'existe pas** sur `BP_EnemyBase`, et
  `PDA_EnemyData` n'a **aucune clé** pour son rayon — alors que `07_TUNING §13` en donne la valeur
  mesurée (16 local, 23 en monde). La doc décrivait un système entier qui n'a jamais été construit.

### Ce que le Tank n'a pas, et il faut le dire

**Sans point faible dorsal, le Tank n'est pas le Tank de la spec.** `SPEC_ENEMIES §6` en fait le
seul ennemi qui récompense le kit de mouvement — *« on tue un Tank en le contournant »*. En l'état
c'est un sac à PV de 400 qu'on abat de face. Le blocage est concret : ajouter la clé au
`PDA_EnemyData` par outil ne marche pas (`§5.161`), c'est une saisie à la main de Louis.

Deux autres manques, moins graves : les **5 clips `A_Tank_*` ne sont pas branchés** (`ABP_Enemy` est
partagé), et **`AttackRange` 350 contre une AoE de 150** le fera frapper dans le vide — à trancher
manette en main, pas sur le papier.
