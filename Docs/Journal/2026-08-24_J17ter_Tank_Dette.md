# J17ter — La dette du Tank est soldée (mais rien n'est joué)

**Date** : 2026-08-24 · **Branche** : `feat/j17-combat-sections` · **Statut** : ⏸️ en attente du test de Louis (`R10`)

---

## Ce qui a été fait

Les **trois** points de dette du Tank listés dans `04_ROADMAP.md`, plus l'onde de choc.

| Chantier | Asset | État |
|---|---|---|
| Point faible dorsal | `BP_EnemyBase` | ✅ implémenté, compilé, **non joué** |
| Marche du Tank | `ABP_Enemy` | ✅ implémenté, compilé, **non joué** |
| Télégraphe au sol | `BP_TankShockwave` + `M_Telegraph_Ring` | ✅ implémenté, **non spawné par personne** |
| `AttackRange` 350 vs AoE 150 | — | ❌ non tranché, manette en main |

---

## Les trois découvertes qui comptent

### 1. Le point faible était bien plus simple que la spec

`SPEC_ENEMIES §2` décrit un `ApplyDamage` qui lirait `HitBone` et appliquerait un multiplicateur.
**C'est faux.** Lecture des graphes réels :

- `BP_EnemyBase.ApplyDamage` n'applique **aucun** multiplicateur et ne lit **jamais** `HitBone`.
- Le calcul est **côté arme** : `BP_LaserWeapon.IsHeadshot` = `ComponentHasTag(Hit.HitComponent, "Head")`.

**Conséquence : un composant taggé `"Head"` vaut le multiplicateur, point.** Le point faible s'est
donc réduit à poser une sphère sur le socket dorsal — **sans toucher ni `ApplyDamage`, ni
`BP_LaserWeapon`, ni aucun DataAsset**, et en contournant `§5.161` par construction.

> **Leçon.** Trois quarts du chantier ont disparu en lisant deux graphes. La spec décrivait une
> intention, pas le code. **Lire l'implémentation avant d'estimer le travail** — pas la spec.

### 2. La spec du Tank est en avance sur le code depuis le début

`SPEC_ENEMIES §6` annonce un `StateTree ST_Enemy_Tank` qui n'existe pas et n'est pas nécessaire
(constaté au J17), un `ApplyDamage` à multiplicateurs qui n'existe pas (constaté aujourd'hui), et
un `WeakPointHitbox` en composant SCS qui n'existait pas. **Trois écarts spec/code sur le même
archétype.** La spec est à réaligner sur le code, pas l'inverse.

### 3. `exists` ment pendant le PIE — et c'est la parade de `§5.158`

Consigné en **`12_PIEGES §5.172`**. `AssetTools.exists` rend `False` sur tout — assets **et
dossiers** — tant qu'une session PIE tourne. Or `§5.158` prescrit précisément `exists` comme parade
au `move` qui ment.

> **Une parade est elle-même un outil, donc elle a elle aussi un domaine de validité.**
> Vérifier un booléen avec un autre booléen du même serveur ne double pas la confiance.
> C'est `find_assets` qui a rétabli la vérité.

---

## Ce qui n'est PAS fait, et qu'il ne faut pas croire fait

- **Rien n'a été joué.** Aucun des trois chantiers n'a été validé manette en main (`R8`).
- **`BP_TankShockwave` n'est spawné par personne.** `BP_EnemyBase` ne l'appelle pas encore : il faut
  le poser à la main dans la Sandbox pour le voir. Le câblage attend l'arbitrage ci-dessous.
- **Conflit de conception sur l'onde de choc.** L'acteur portait déjà 8 variables de *gameplay*
  (`Damage`, `SpeedPenaltyPercent`, `LaunchHorizontal/Vertical`…) posées par une session
  antérieure, là où le travail d'aujourd'hui en a fait un télégraphe **purement visuel**. Les deux
  conceptions s'excluent ; **rien n'a été supprimé**, l'arbitrage revient à Louis.
- **La tête du Tank vaut toujours ×3.** Le point faible *autorise* le contournement, il ne le
  *force* pas. Le « casque » n'a pas été posé — la doc ne le demande pas.
- **Le stagger sur point faible** (`SPEC_ENEMIES §6`) n'est pas branché. Le tag `"WeakPoint"` est
  posé pour ça, mais il faudrait renseigner `HitBone` dans `BP_LaserWeapon` (asset partagé, donc
  son propre passage).
- **`A_Tank_Walk` est lu à 2.574×.** Les pieds ne patinent plus (play rate = `Speed / 136`), mais
  une marche lourde lue à 2.574× **trottine**. Le poids est attaqué par la cadence.

---

## Pièges neufs consignés

`§5.163` → `§5.172` (10 entrées), dont :
- **`§5.172`** — `exists` ment pendant le PIE (ci-dessus).
- **`§5.163`** — un AnimGraph ne voit que ses **propres** variables ; `AnimState` ne discrimine pas
  l'archétype hors attaque (il vaut 0 pour les trois).
- **`§5.167`** — `SetScalarParameterValue` pose par défaut la version *Material Parameter
  Collection* : ça compile, et ça n'écrit le paramètre **nulle part**.

---

# Addendum — L'AoE et l'onde de choc sont branchées *(même jour, demandé par Louis)*

Louis a tranché l'arbitrage laissé ouvert plus haut : **l'onde de choc est du gameplay**, c'est elle
qui inflige les dégâts. Et il a demandé que le Tank frappe **de plus loin**.

## Ce qui est câblé

- **Un acteur, deux phases.** `BP_TankShockwave` est spawné **à l'entrée en `Windup`** (dans
  `UpdateAI`), pas au moment du coup — sinon le télégraphe n'avertirait de rien. Phase télégraphe
  `0 → 1.2 s` (l'anneau se remplit, zéro dégât), puis phase onde `1.2 → 1.55 s` (le front s'étend
  de 0 à 400 uu et frappe **une seule fois**, garde `bHasHit`).
- **`AttackRange` 150 → 400**, aligné sur `MaxRadius`. Le Tank arme quand le joueur est dans la zone
  qu'il **va** couvrir : la seule valeur qui ne le fait ni frapper dans le vide, ni armer trop tard.
- Les deux horloges (FSM et onde) lisent **la même clé** `attackWindupTime` : elles ne peuvent pas
  diverger.
- `LaunchHorizontal` / `LaunchVertical` câblés mais **à 0**. Projeter le joueur lui retire le
  contrôle, et `SPEC_ENEMIES §6` ne demande que dégâts + malus de vitesse. Le levier existe pour
  être essayé, pas pour s'appliquer sans qu'on l'ait voulu.

## Le piège qui a structuré le chantier

**La double application.** `TickAttack` applique déjà `TakeEnemyHit` via son `SphereTrace` de 150 uu.
Si l'onde frappait **en plus**, le joueur prendrait **60 au lieu de 30** — et c'est précisément le
genre de bug qui a coûté une session entière à ce projet (l'origine de `R12`).

Parade : pour le Tank, l'onde **remplace** le trace, elle ne s'y ajoute pas. Un `Branch` sur
`ArchetypeIndex == 2` inséré dans `TickAttack` laisse le pin `then` **sans aucune connexion
sortante** — le trace ne s'exécute jamais pour le Tank. Même discriminant que
`ApplyWeakPointHitbox`, écrite le matin même : un seul mécanisme, pas deux.

## ⚠️ L'effet de bord qui change le comportement du Tank

**`acceptanceRadius` (140) n'est lu NULLE PART dans `BP_EnemyBase`** — vérifié graphe par graphe.
C'est `AttackRange` qui coupe le déplacement. Conséquence directe de `AttackRange = 400` :

> **Le Tank ne vient plus au corps-à-corps. Il se fige à 4 m et frappe de là.**

Ce n'est pas un bug, c'est la conséquence mécanique de la valeur demandée — mais c'est un
**changement de fantasme** : le « péage » qui vous barre la route devient un canon de zone à
distance. À valider manette en main. Curseur si ça ne va pas : découpler `AttackRange` (portée de
déclenchement) de `MaxRadius` (portée de frappe), en gardant `AttackRange` plus court.

## Limite connue, non corrigée car non demandée

**Stagger le Tank pendant son windup n'annule pas l'onde** : l'acteur est indépendant une fois
spawné. À traiter le jour où le stagger sur point faible sera branché.

## Pièges consignés en plus

`§5.173` (pas de variable class-ref créable par outil ; poser la classe en littéral **retype** le
nœud de spawn, donc pas de `Cast`) · `§5.174` (**une erreur d'outil rattrapée par `try/except` fait
quand même jeter le résultat de `run()`**) · `§5.175` · `§6.34` (`bCanEverTick` posé par le
compilateur ; un Event Tick en stub vide = Tick mort).

---

# Addendum 2 — Recalibrage après le 1ᵉʳ playtest de l'onde *(même jour)*

**Le télégraphe est validé en jeu** : l'anneau s'affiche au sol, le matériau et la phase visuelle
fonctionnent. C'était la seule inconnue non mesurable en headless, elle est levée.

Retour de Louis : *« il tape pas devant lui mais sur lui »*. L'onde était centrée sur
`GetActorLocation()` — le Tank se slammait les pieds.

## Les cinq changements

| Clé | Avant | Après |
|---|---|---|
| `attackDamage` | 30 | **80** |
| `attackRange` | 400 | **700** |
| `ShockwaveForwardOffset` *(neuve, sur `BP_EnemyBase`)* | — | **250** |
| `MaxRadius` | 400 | **550** |
| `LaunchHorizontal` / `LaunchVertical` | 0 / 0 | **1200 / 500** |

Toutes relues sur les assets après écriture, indépendamment du compte-rendu.

## Comment anneau et dégâts ne peuvent pas diverger

Pas de variable « épicentre » : **c'est l'acteur entier qui est spawné devant le Tank**
(`GetActorLocation + Forward × 250`, projeté au sol). L'anneau est un composant enfant, et
`TryHitPlayer` comme `ApplyShockwaveHit` mesurent depuis `GetActorLocation(self)`. Les trois lisent
**la même transform** — il n'existe aucun chemin de code où le décalque et la zone puissent être à
deux endroits différents. Même logique pour `MaxRadius`, qui alimente à la fois l'échelle du mesh et
le seuil de collision.

**L'épicentre est figé au spawn et ne suit pas le Tank.** C'est le bon design : la zone est décidée
à l'avance, donc **esquivable**. Une zone qui te colle n'est pas esquivable, elle est subie —
« FUN À CONTRÔLER ».

## La projection

`Dir = Normalize(PlayerLocation − Epicentre)` avec **Z écrasé avant** normalisation, repli explicite
sur le `ForwardVector` du Tank si le joueur est à moins d'1 uu du centre (aucun `Normalize` de
vecteur nul ne décide de quoi que ce soit).

> 📌 **Deux bugs muets attrapés au passage** : `bXYOverride` et `bZOverride` de `LaunchCharacter`
> étaient **tous deux à `false`** dans le graphe livré le matin — un joueur à 2000 uu/s n'aurait
> **rien senti** d'une impulsion de 1200. Corrigés. C'est exactement le motif `§6.24` : une clé que
> personne ne lit, sans erreur ni warning.

## Contrôles de cohérence

- Portée de frappe max = `250 + 550` = **800 uu** ; `AttackRange = 700 < 800` → le Tank arme
  toujours dans une zone où il touche, avec 100 uu de marge. **Refaire ce calcul si l'une des trois
  valeurs bouge.**
- L'onde couvre `550 − 250` = **300 uu derrière l'épicentre**, donc derrière le Tank : il n'est pas
  devenu inoffensif au contact.
- Front à `550 / 0.35` = **1571 uu/s** contre 1900–2300 en sprint → **fuir vers l'extérieur marche
  encore**. C'est la propriété à préserver.
- La garde anti-double-dégâts de `TickAttack` revérifiée **au pin** : 32 nœuds avant et après, pin
  `then` du `Branch ArchetypeIndex == 2` toujours sans connexion sortante.

## ⚠️ Le point à juger manette en main

`AttackRange = 700` et `acceptanceRadius` non lu → **le Tank s'arrête à 7 m et ne vient plus jamais
au contact.** Louis l'a demandé (« il attaque de loin, il a des grands bras »), mais le risque est
qu'il devienne une **tourelle passive** au lieu d'un péage. C'est le curseur n°1 du prochain
playtest.

## Pièges consignés

`§5.176` — **le `type_id` d'un getter est préfixé par sa CATÉGORIE** (`Variables|Combat|GetX`).
C'est la moitié du diagnostic de `§5.161`, qui était donc **partiellement faux** : la route
DataAsset n'était peut-être pas fermée, seulement mal adressée. À revérifier un jour.
`§5.177` (convention `Option 0/1` d'un `Select`, mesurée et non devinée) · `§5.178`.

---

# Addendum 3 — La zone passe à 950 uu *(même jour, 2ᵉ playtest)*

Retour de Louis sur le recalibrage précédent : *« c'est mieux mais il faudrait que la zone soit
1,5 à 2× plus grande tout en gardant cette même range d'activation »*.

**`Tank_ShockwaveMaxRadius` : 550 → 950** (×1.73). **Une seule valeur changée.** `AttackRange`
reste à **700**, `ForwardOffset` à **250**, `ExpandTime` à **0.35** — Louis a explicitement validé
la range d'activation, on n'y touche pas.

Relu sur le CDO après compilation : `maxRadius 950`. La même variable pilote le rayon de dégâts et
l'échelle de l'anneau, donc le télégraphe grandit avec la zone sans intervention.

## ⚠️ La conséquence qu'il faut regarder en jeu

| | Avant | Après |
|---|---|---|
| Portée de frappe (`Offset + MaxRadius`) | 800 uu | **1200 uu** |
| Marge sur `AttackRange` (700) | 100 uu | **500 uu** |
| Couverture derrière le Tank | 300 uu | **700 uu** |
| **Vitesse du front** (`MaxRadius / ExpandTime`) | 1571 uu/s | **2714 uu/s** |

**Le front est maintenant PLUS RAPIDE que le sprint du joueur** (1900–2300 uu/s constatés,
`overdrive-vitesse-reelle-en-jeu`). La propriété « on peut fuir l'onde vers l'extérieur », posée au
J17quater et préservée jusqu'ici, **est perdue**.

Ça reste jouable, et c'est même défendable : **l'esquive se déplace du front vers le télégraphe.**
La zone est annoncée 1,2 s à l'avance, elle est fixe, et sortir de 1200 uu en 1,2 s demande
1000 uu/s — largement sous le sprint. Le joueur a donc toujours une porte de sortie, mais elle est
**avant** le coup, plus **pendant**.

> **C'est un changement de nature, pas un réglage.** Il n'a pas été demandé explicitement : il
> tombe mécaniquement de `MaxRadius × 1.73` à `ExpandTime` constant. Je l'applique tel quel plutôt
> que de compenser en douce — mais il doit être jugé manette en main.

**Curseur si l'onde devient injuste** : `ExpandTime` à **0.50** ramène le front à 1900 uu/s et rend
l'onde à nouveau fuyable, au prix d'une expansion qui dépasse `attackDuration` (0.467).
