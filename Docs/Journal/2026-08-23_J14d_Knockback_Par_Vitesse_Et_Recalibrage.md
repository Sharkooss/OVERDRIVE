# Journal — 2026-08-23 — J14d

**Objectif du jour** : deux tâches liées par **une seule mesure**.
**Arbitrage cadre** : `D74` (`Docs/11_ARBITRAGES.md`).

---

## La mesure qui fonde tout

Louis, manche en main le 2026-08-23 :

> « 3000 uu/s c'est vraiment beaucoup, en moyenne j'ai l'impression de tourner aux alentours
> des **1900 2300** à peu près »

C'est la vitesse de **croisière réelle**. Les pics à 4000+ sont des dashs ou des sorties de wall
ride. Tout le juice du J14 avait été calé sur ces pics — donc sur des vitesses que Louis
n'atteint qu'en pointe. C'est la famille `12_PIEGES §6.24` : **des clés parfaitement écrites qui ne
pilotent rien dans les faits**.

Les deux lots du jour découlent de cette phrase, et d'elle seule.

---

## Fait

### 1 — Knockback melee proportionnel à la vitesse du joueur (`D74`)

Demande de Louis :

> « j'aimerais aussi rajouter le fait que quand on pousse un ennemi il soit propulsé
> proportionnellement à ma speed, genre si on le pousse à 1500 uu/s il part beaucoup moins loin
> qu'à 3000 »

**Scope neuf, validé par lui** : ce n'était spécifié nulle part.

#### La contrainte qui a dicté toute la forme

`Melee_Knockback` sort de **quatre playtests successifs** (`D61` → `D65`) et Louis l'a validé.
Le risque n'était pas d'écrire la feature — c'était de **casser ce travail sans s'en rendre compte**.
Trois garde-fous, décidés avant d'écrire une ligne :

1. **`Influence = 0` doit rendre le comportement EXACT.** Pas « proche » : bit à bit.
2. **Le pivot est la croisière réelle** (`Ref = 2000`), donc là où Louis passe son temps le
   multiplicateur vaut **1** et rien ne change.
3. **Borner des deux côtés** : sans plancher un joueur à l'arrêt annule le knockback, sans plafond
   un pic de dash sort l'ennemi du niveau.

#### La formule

```
HSpeed     = VectorLengthXY(CMC.Velocity)                  // la SOURCE moteur (§6.12)
Ratio      = SafeDivide(HSpeed, Melee_KnockbackSpeedRef)
RawMult    = Lerp(1, Ratio, Melee_KnockbackSpeedInfluence)  // = 1 + Infl × (Ratio − 1)
Mult       = Clamp(RawMult, MultMin, MultMax)
ScaledNorm = Lerp(0, Melee_Knockback, Mult)                 // = Melee_Knockback × Mult

Impulse.X  = Dir.X × ScaledNorm
Impulse.Y  = Dir.Y × ScaledNorm
Impulse.Z  = Melee_KnockbackUp + Lift                       // INCHANGÉ
```

#### Pourquoi `Z` n'est pas touché — ce n'est pas un oubli, c'est le point structurel

`D65` a posé la règle **`1/Knockback_AirDrag ≥ t_air`**, et `t_air` ne dépend **que** du vertical.
En laissant `Melee_KnockbackUp + Lift` hors de la chaîne du multiplicateur, `t_air` reste
rigoureusement le même — **1.22 s à plat, 2.24 s au zénith** — et `1/0.6 = 1.67 s` reste au-dessus
de la même valeur qu'hier.

> **Aucune des cinq valeurs de `D65` n'a besoin de bouger.** La règle tient *par construction*,
> pas parce qu'on l'a recalibrée. C'est exactement le raisonnement que `D63` avait utilisé pour
> faire disparaître le bug du zénith « par construction, pas par un clamp qu'on pourrait mal
> calibrer ».

`D63` (yaw seul) et `D64` (Lift borné sur Z) sont donc **intacts** : on multiplie **la norme**,
jamais la direction.

#### La démonstration de non-régression, pas à pas

À `Influence = 0`, quelle que soit la vitesse du joueur :

| Étape | Calcul | Résultat |
|---|---|---|
| `RawMult` | `Lerp(1, Ratio, 0)` = `1 + 0 × (Ratio − 1)` | **`1`** — en IEEE-754 le produit par zéro d'un nombre fini est zéro **exact**, et `1 + 0 = 1` exact |
| `Mult` | `Clamp(1, 0.5, 1.6)` | **`1`** — les bornes encadrent 1, le clamp est l'identité |
| `ScaledNorm` | `Lerp(0, K, 1)` = `0 + 1 × (K − 0)` | **`K`** — la multiplication par `1.0` est exacte |

L'impulsion produite est **le même motif de bits** qu'avant le J14d.

⚠️ **Cette garantie a une condition** : `MultMin ≤ 1 ≤ MultMax`. Si Louis met un jour le plancher
au-dessus de 1 ou le plafond en dessous, `Influence = 0` cesse d'être neutre. C'est écrit dans les
notes des deux clés.

`SafeDivide` protège en plus le cas `Ref = 0` : il rend `0` au lieu d'un NaN, donc le multiplicateur
tombe à `1 − Influence` — borné, jamais empoisonné.

#### Table livrée (`Influence = 1`, `Ref = 2000`, bornes `[0.5 ; 1.6]`)

Portée à visée plate, `d = v₀/k × (1 − e^(−k·t_air))` avec `k = 0.6`, `t_air = 1.22 s` :

| `HSpeed` joueur | Mult | Norme (uu/s) | Portée (uu) |
|---|---|---|---|
| 0 (arrêt) | 0.50 (plancher) | 1350 | 1168 |
| **1500** | 0.75 | 2025 | **1752** |
| 1900 (bas de croisière) | 0.95 | 2565 | 2219 |
| **2000 (`Ref`)** | **1.00** | **2700** | **2336** ← ressenti `D65` inchangé |
| 2300 (haut de croisière) | 1.15 | 3105 | 2687 |
| **3000** | 1.50 | 4050 | **3503** |
| ≥ 3200 | 1.60 (plafond) | 4320 | 3737 |

La demande littérale est satisfaite : **1500 → 1752 uu contre 3000 → 3503 uu**, exactement le
**double** de portée. (Contrôle de cohérence du modèle : à `Mult = 1` il donne 2336 uu, contre les
2342 uu écrits dans `07_TUNING §12` au `D65` — 0.3 % d'écart, le modèle est bon.)

#### Ce que j'ai vérifié, et comment

| Contrôle | Résultat |
|---|---|
| Comptage de nœuds avant / après (`§2.2b`) | **34 → 45**, soit exactement les 11 nœuds voulus. Aucun empilement |
| Tally des `type_id` (`§2.2c`) | 5 doublons, **tous attendus** : 2 `BreakRotator` (yaw/pitch), 2 `BreakVector` (X/Y), 2 `Clamp` (pitch + multiplicateur), 3 `float*float` (X, Y, pitch boost), 2 `Lerp` (les miens) |
| Accessibilité en **deux temps** (`§2.2d`) | **45 vivants / 45.** Zéro nœud mort, impur ou pur |
| Insertion silencieuse de getter (`§2.21`) | Aucune. Chaque `self` est alimenté **directement** par la variable voulue — relu pin par pin. La chirurgie `create_node` + `connect_pins` ne peut pas « inventer » un chemin, contrairement au writer DSL |
| Chaîne d'exec relue depuis l'entrée | `Entry → Cast → ApplyDamage → ApplyKnockback → Branch → Set → NotifyMeleeHit`, inchangée |
| `MeleeKnockback` ne nourrit plus que le multiplicateur | Confirmé : ses deux anciens liens vers les axes X et Y sont **cassés**, il ne sort plus que vers le `Lerp` |
| Compilation `warnings_as_errors` | Verte, sur `BPC_Melee` **et** `BP_PlayerCharacter` |
| Défauts sur les porteurs (`§5.42`) | CDO ✅ · `BP_PlayerCharacter_C:Melee_GEN_VARIABLE` ✅ · **instance PIE ✅ `1 / 2000 / 0.5 / 1.6`** |
| Nombre de porteurs | `find_actors` → **zéro** `BP_PlayerCharacter` posé en niveau. Il naît du `PlayerStart`, donc **2 porteurs et non 4** : le n°4 de `§5.75` n'existe pas ici |

### 2 — Speed lines recalées sur la croisière réelle

`SpeedLines_StartSpeed` **2500 → 1900** · `SpeedLines_FullSpeed` **5000 → 3000**.

À 2100 uu/s — le milieu de la croisière de Louis — les traits étaient à **zéro**, puisque le seuil
de départ valait 2500. Et 5000 n'est atteint par **aucune** trajectoire du jeu : dash et sortie de
wall ride plafonnent vers 4000–4500. La clé haute ne pouvait donc jamais servir.

Relu sur les **trois** porteurs après recompilation : CDO `1900 / 3000 / 0.05`, template SCS
`1900 / 3000 / 0.05`, **instance PIE `1900 / 3000 / 0.05`**. Les anciennes valeurs sont conservées
à côté des neuves dans `07_TUNING §16` : le retour arrière est un copier-coller.

---

## Pas fait / à la main de Louis

### `CF_FOVBySpeed` — table à saisir manuellement

**Aucune tentative d'écriture n'a été faite** : aucun outil MCP n'écrit les clés d'un `CurveFloat`
(`12_PIEGES §5.114`), et la consigne était explicite.

| Clé | Time (`uu/s`) | Value (`°`) | Ancienne |
|---|---|---|---|
| 1 | **0** | **0** | inchangée |
| 2 | **1800** | **0** | `1500 → 0` |
| 3 | **3000** | **25** | `4000 → 25` |

Tangentes **aplaties** (`Auto` / `Flat`) sur les trois clés.

Effet attendu, en tangentes aplaties (≈ `smoothstep`) :

| `HSpeed` | Avant (1500→4000) | **Après (1800→3000)** |
|---|---|---|
| 1900 | 1.7° | 0.5° |
| 2100 | 3.6° | 3.9° |
| 2300 | 6.0° | **9.4°** |
| 3000 | 16.2° | **25° (plein)** |

Le vrai gain n'est pas au milieu de la croisière — il est **en haut** : un pic à 3000 uu/s donne
enfin le **plein effet** au lieu des deux tiers, et la croisière basse reste calme (le FOV ne
« respire » pas pour rien).

> ⚠️ **Je ne peux pas relire cette courbe non plus.** Si le FOV ne suit pas la table après saisie,
> la première hypothèse reste les **clés résiduelles de `ContentIntroCurve`** dont l'asset est né
> par duplication — signature : un additif **non nul à vitesse nulle** (0.59° mesuré le 2026-08-22).

---

## L'échafaudage, et la question qu'il tranche

⚠️ **Deux `PrintString` restent dans `ApplyMeleeHit`.** 45 nœuds réels + 4 de sonde = **49**.

Ils existent pour une raison précise, et pas par prudence rituelle. Faute de nœud `float*float`
créable (cf. piège `§5.134`), la multiplication passe par `Lerp(0, Melee_Knockback, Mult)` — donc
par un `Alpha` qui vaut jusqu'à **1.6**. Si `UKismetMathLibrary::Lerp` clampait son `Alpha` à
`[0, 1]`, tout multiplicateur supérieur à 1 serait **silencieusement ramené à 1**.

Ce bug serait **à moitié invisible** : les multiplicateurs `< 1` continueraient de fonctionner,
Louis sentirait « ça part moins loin quand je suis lent » — ce qui est vrai — et ne remarquerait
jamais que « ça part plus loin quand je suis rapide » ne s'est jamais produit. C'est exactement le
profil de bug que `R12` existe pour empêcher, et « je suis quasi sûr que `Lerp` n'est pas clampé »
n'est pas un diagnostic.

**Arbre de décision, écrit AVANT le test :**

| Sonde `MULT` | Sonde `NORME` | Conclusion |
|---|---|---|
| ≈ `SPEED×10 / 2000` | `MULT × 2700` | ✅ **Tout marche.** Je retire la sonde |
| **1.50** | **2700** (au lieu de 4050) | 💀 **`Lerp` clampe `Alpha`.** Je remplace le nœud par `MapRangeUnclamped` |
| **1.00** à 3000 uu/s | — | La chaîne de vitesse est morte : `HSpeed` mal lu, ou `Influence` à 0 sur l'instance |
| **0.50** à 3000 uu/s | — | `Ref` lu à 0 → `SafeDivide` rend 0 → contrôler le porteur des défauts |

Le retrait de l'échafaudage sera **prouvé par recomptage** : retour à **45**.

---

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| **`D74`** — knockback proportionnel à la vitesse, norme horizontale seule, pivot sur la croisière réelle, borné des deux côtés | `11_ARBITRAGES.md` (journal), `SPEC_COMBAT §7.2`, `07_TUNING §12` |
| Le multiplicateur ne touche **pas** l'axe Z — c'est ce qui préserve `D65` sans recalibrage | `SPEC_COMBAT §7.2`, `07_TUNING §12` |
| `Influence = 0` est le **contrat de retour arrière**, démontré bit à bit | `SPEC_COMBAT §7.2` |
| Multiplication écrite en `Lerp(0, X, α)` faute d'opérateur promotable créable | `12_PIEGES §5.134`, `SPEC_COMBAT §7.2` |

## Valeurs modifiées

| Clé | Ancien | Nouveau | Raison |
|---|---|---|---|
| `Melee_KnockbackSpeedInfluence` | — | **1.0** | `D74`, clé neuve. `0` = retour arrière exact |
| `Melee_KnockbackSpeedRef` | — | **2000** | `D74`, clé neuve. Croisière réelle mesurée |
| `Melee_KnockbackSpeedMultMin` | — | **0.5** | `D74`, clé neuve. Un joueur à l'arrêt ne doit pas annuler le knockback |
| `Melee_KnockbackSpeedMultMax` | — | **1.6** | `D74`, clé neuve. Un pic de dash ne doit pas sortir l'ennemi du niveau |
| `SpeedLines_StartSpeed` | 2500 | **1900** | L'effet était à zéro pendant toute la conduite normale |
| `SpeedLines_FullSpeed` | 5000 | **3000** | 5000 n'était atteint par aucune trajectoire |
| `CF_FOVBySpeed` clés 2 / 3 | `1500→0` / `4000→25` | **`1800→0` / `3000→25`** | ⏳ **à saisir à la main** — décrit une intention, pas l'état de l'asset |

Toutes reportées dans `07_TUNING §19` (historique des calibrations).

## Ressenti de playtest

⏳ **Rien n'a été joué.** Je peux prouver que le graphe est propre, que les valeurs descendent
jusqu'à l'instance de jeu et que le retour arrière est exact — **je ne peux pas dire si c'est fun**
(`R8`). Checklist de test remise à Louis ; commit en attente de son retour (`R10`).

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| `create_node` refuse `Math\|Float\|float*float` alors que 3 exemplaires vivent déjà dans la fonction | 🔴 bloquant | ✅ contourné par `Lerp(0, X, α)` — `12_PIEGES §5.134` |
| 4 outils aux paramètres indevinables, une erreur par paramètre manquant | 🟠 | ✅ consigné — `§5.135` |
| Les composants se lisent `"None"` sur le CDO de l'hôte (pas d'erreur, juste le mauvais objet) | 🟠 | ✅ consigné — `§5.136` |

## Pièges neufs consignés

`12_PIEGES §5.134` · `§5.135` · `§5.136`.
