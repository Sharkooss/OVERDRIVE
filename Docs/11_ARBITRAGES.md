# 11 — ARBITRAGES

> **Décisions tranchées définitivement.** Quand deux documents se contredisaient, c'est ici qu'on a choisi.
> Ce document a **autorité immédiatement après `CLAUDE.md`**. Une spec qui le contredit est en tort.
>
> Ne rouvre pas un arbitrage sans une raison de playtest. Écris alors la nouvelle décision ici, datée.

Établi le **2026-08-18** après audit de cohérence de la documentation de préproduction.

---

## D1 — Mort, vies et portée d'une run  🔄 *révisé le 2026-08-18*

**Décision** :

| Portée | Ce qui se passe |
|---|---|
| **Mort en cours de niveau** | Respawn au dernier checkpoint du **niveau courant**. Upgrades **conservés**. `Score_DeathPenalty` appliqué, style reset, chrono qui continue. `LivesRemaining -= 1` |
| **Passage au niveau suivant** | Upgrades **conservés**. Vies **non rechargées** |
| **`LivesRemaining` tombe à 0** | **RUN PERDUE.** Écran `Run Failed`, retour au menu |
| **Retour au menu / nouvelle run** | Reset total : niveau 1, **0 upgrade**, `Run_MaxLives` vies |

`Run_MaxLives = 3` (`07_TUNING §18`).

**Pourquoi** : le GDD se contredisait entre §1 (« à la mort la run est perdue ») et §50
(« les upgrades restent actifs »). Louis a tranché le 2026-08-18 : les upgrades se gardent
**au sein d'une run**, jamais entre deux runs — et un compteur de vies fournit la vraie
condition de défaite qui manquait.

**Conséquence** : le système de vies **entre au scope** (il en était explicitement exclu).
`S_RunState` gagne `LivesRemaining`. Le HUD affiche les vies. `E_GameState.RunFailed` est
désormais atteignable.

---

## D2 — Rendu : ÉCLAIRÉ, Lumen et VSM ACTIFS  🔄 *révisé le 2026-08-18*

**Décision** : le jeu est **éclairé**, en plein jour. **Lumen et Virtual Shadow Maps restent activés.**
Cel-shading obtenu par post-process de **posterisation** sur une scène éclairée normalement,
plus des outlines Sobel. Pas d'Unlit.

Réglages : `r.DynamicGlobalIlluminationMethod=1` · `r.ReflectionMethod=1` · `r.Shadow.Virtual.Enable=1`
— c'est-à-dire **on ne touche à rien**, le template est déjà correct.

Recommandé mais non bloquant : `r.Substrate=0` et Nanite off sur les meshes low-poly
(aucun gain sur de la géométrie à 500 tris, et Substrate complique les matériaux).

**Pourquoi** : la nouvelle DA (`KEYART_REF_02.png`) est une ville blanche en plein soleil avec
des ombres portées franches et un ciel bleu. Ces ombres **sont** le rendu — les simuler en Unlit
coûterait plus cher que de laisser Lumen les calculer, et le résultat serait plat.
La v1 (néon nocturne) justifiait l'Unlit ; la v2 ne le justifie plus.

**Conséquence** : `SPEC_ART_DIRECTION §4 et §9` sont à réécrire (éclairage réel, un `DirectionalLight`
+ `SkyLight` + `SkyAtmosphere` par niveau). Budget perf à surveiller : c'est le nouveau risque n°1.
`BP_LightingRig` pilote désormais de vraies lumières, pas seulement `MPC_Global`.

---

## D3 — Couleurs de gameplay  🔄 *révisé le 2026-08-18*

**Décision** : `Docs/ArtDirection/PALETTE.md` fait autorité sur toute couleur, sans exception.

| Information | Token |
|---|---|
| Laser, dash, melee, traînée — **le joueur** | `OD_Magenta_Player` |
| Surface de wall ride, rail, boost — **la traversée** | `OD_Red_Traversal` |
| Signalétique directionnelle, chevrons | `OD_Purple_Primary` |
| Ennemi (visière, émissif, projectile) | `OD_Amber_Enemy` |
| Heat / overheat / warning | `OD_Amber_Heat` |
| Danger, kill volume | `OD_Red_Danger` |

**Pourquoi la refonte** : la v1 se lisait sur un monde sombre et neutre. La v2 se lit sur un monde
**blanc**, et le décor lui-même emploie du rouge et du violet. On a donc rendu ces deux couleurs
**fonctionnelles** au lieu de les interdire : le rouge marque ce qu'on parcourt, le violet indique
la direction. Le cyan disparaît de la palette ; l'ennemi passe à l'orange, seule teinte chaude
libre qui ressort sur du blanc.

**Conséquence** : toute mention de `OD_Cyan_Accent` ou `OD_Red_Enemy` est caduque.
Sur un fond clair, **une information de gameplay doit être foncée ou très saturée** — l'inverse de la v1.

---

## D4 — Hitboxes ennemis : Sphere Collision, PAS de Physics Asset

**Décision** :
- `SkeletalMeshComponent` en **`NoCollision`**
- **Capsule** = hitbox corps
- **`SphereCollision` nommée `Head`**, attachée au socket de tête = hitbox headshot
- Aucun `PHYS_Enemy_*` à produire

`IsHeadshot()` teste `Hit.Component == HeadSphere`, **jamais** `Hit.BoneName`.

**Pourquoi** : per-bone tracing sur un skeletal mesh en mouvement à 3000 uu/s relatif est coûteux
et imprécis. Une sphère est gratuite, déterministe, et se règle visuellement en 30 secondes.

**Conséquence** : le préfixe `PHYS_` de `06_CONVENTIONS §2` ne sert plus qu'aux boss, s'ils en ont besoin.
`SPEC_COMBAT §3.3 / §5.1 / §13` doivent être réécrits sur ce modèle.

---

## D5 — Mort des ennemis : RAGDOLL **puis** dissolve  🔄 *révisé le 2026-08-21 (D67)*

**Décision (2026-08-21, Louis)** : à la mort, l'ennemi part en **ragdoll** pendant
`Death_RagdollDuration`, **puis** joue le dissolve piloté par `DissolveAmount` sur `M_Toon_Enemy`
pendant `Death_DissolveDuration`, puis est détruit. Le ragdoll **hérite de la vélocité courante**,
donc un ennemi tué en plein vol de knockback continue sa trajectoire et s'écrase au lieu de tomber
sur place.

> Demande littérale : *« j'aimerais que l'ennemi ragdoll quand il meurt et ensuite quelques
> secondes après on y applique un dissolve material qui fait disparaître le corps »*.

**Ce que disait la version d'origine, et pourquoi elle tombe.** Le ragdoll était refusé pour trois
coûts : un Physics Asset à régler, du CPU par cadavre, et des collisions parasites à 3000 uu/s.
Les trois sont payés ou neutralisés :

| Coût annoncé | Ce qui a été fait |
|---|---|
| 1 `PHYS_*` par archétype | `PHYS_Enemy_Grunt` généré, **11 corps sphériques**, 10 contraintes. Une sphère n'a pas d'orientation : impossible de poser une capsule de travers faute de connaître l'axe local de chaque os |
| Simulation × N cadavres | le corps vit `1.5 + 0.5 = 2.0 s` puis `DestroyActor`. À 3000 uu/s le joueur est à 6000 uu quand il disparaît |
| Cadavres percutables | capsule et `HeadHitbox` en `NoCollision` à **T+0** · le mesh passe sur le preset moteur `Ragdoll` (`Pawn → Ignore`, le joueur traverse) · et le canal `Weapon` est forcé à `ECR_Ignore` **dans le graphe**, sinon un cadavre mangerait les tirs pendant 2 s |

**Ce qui NE change pas** : `D4` (hitboxes = deux `Sphere Collision` + la capsule, jamais de trace
par bone) reste entier — le Physics Asset ne sert **qu'**au ragdoll, jamais à la détection de tir.
`Corpse_LifeSpan` reste supprimée ; les deux seuls délais sont `Death_RagdollDuration` et
`Death_DissolveDuration`, tous deux dans `PDA_EnemyData`, donc **per-archétype** (cf. `D62`).

**Si le ragdoll n'est pas fun en main** : la sortie tient en un chiffre — `Death_RagdollDuration = 0`
dans `DA_Enemy_*` restaure le comportement d'origine (dissolve immédiat) sans toucher une ligne de
Blueprint.

---

## D6 — Hit-stop : `BPC_HitStop` sur `PC_Overdrive`, point unique

**Décision** : un seul propriétaire, le PlayerController.

```
BPC_HitStop  (sur PC_Overdrive)
  RequestHitStop(RealDuration: float, Dilation: float, Priority: int) → bool bAccepted
```

Règles :
- Si un hit-stop est actif : accepté **uniquement** si `Priority` est strictement supérieure. Sinon ignoré.
- Refusé si moins de `HitStop_MinInterval` s'est écoulé depuis le dernier.
- La durée est en **temps réel** : le timer de sortie utilise un timer non affecté par la dilatation.
- **Exclus du ralenti** : l'audio (`Sound Class` avec pitch non lié au time dilation) et l'UI.

Priorités : `MeleeHit = 5` · `Headshot = 10` · `WallSlam = 20` · `Boss phase = 30`.

**Pourquoi** : `Set Global Time Dilation` est un état global — il ne peut pas avoir trois propriétaires.
Le PlayerController survit au respawn du pawn, contrairement au `BP_PlayerCharacter`.

**Conséquence** : `BPFL_Overdrive::DoHitStop` n'existe pas (une Function Library ne peut pas porter d'état).
À ajouter à `05_ARCHITECTURE §2`. Corriger `SPEC_VFX §4.1` et `SPEC_CAMERA_JUICE §6`.

---

## D7 — Camera shakes : préfixe `CS_`, dossier `Player/Blueprints/Shakes/`

**Décision** : `CS_LaserFire`, `CS_Headshot`, `CS_MeleeHit`, `CS_TakeDamage`, `CS_HardCollision`, `CS_WallSlam`.
`06_CONVENTIONS §2` fait autorité sur les préfixes, sans exception.

**Conséquence** : `BP_Shake_*` et le dossier `Player/Camera/` n'existent pas. Corriger `SPEC_VFX §4.2`.
`Shake_WallSlam` (`07_TUNING §16`) est bien câblé sur `CS_WallSlam` — la clé n'est pas orpheline.

---

## D8 — Polices : Chakra Petch + Rajdhani

**Décision** :

| Asset | Police | Usage | Licence |
|---|---|---|---|
| `F_Overdrive_Display` | **Chakra Petch** | titres, rank, gros chiffres | SIL OFL 1.1 |
| `F_Overdrive_Data` | **Rajdhani** | valeurs, HUD, tableaux | SIL OFL 1.1 |

Font Cache : **Offline** (build reproductible, pas de hitch de cache au premier affichage).

**Pourquoi** : `SPEC_ART_DIRECTION` a autorité sur la DA, et ces deux polices correspondent à
l'esthétique technique/condensée du key art. Les deux sont libres d'usage commercial.

**Conséquence** : `F_Overdrive_Mono` n'existe pas. Corriger `SPEC_UI_HUD §10`.

---

## D9 — `MPC_Global.PlayerSpeed01` : une seule formule

**Décision** :

```
PlayerSpeed01 = Clamp( (HorizontalSpeed - SpeedLines_StartSpeed)
                       / (SpeedLines_FullSpeed - SpeedLines_StartSpeed), 0, 1 )
```

- **Écrit par** `BPC_MovementState`, et par personne d'autre.
- **Cadence** : timer unique **20 Hz** dans `BPC_MovementState`, qui alimente aussi le vent (`MS_Wind_Speed`).
- **Ne sert PAS au FOV.** Le FOV lit la vitesse brute via `CF_FOVBySpeed` (`SPEC_CAMERA_JUICE §2`).

**Pourquoi** : ce scalaire n'existe que pour les **effets de vitesse** (speed lines, aberration, vignette).
Le normaliser sur `Speed_HardCap` rendrait les effets invisibles avant 5000 uu/s.
Un seul écrivain, une seule cadence, un seul point de maintenance.

**Conséquence** : `BPC_PlayerStats` n'écrit rien dans `MPC_Global`. `WBP_SpeedMeter` passe à 20 Hz.

---

## D10 — `BPI_Damageable` : 4 fonctions, signature définitive

**Décision** :

```
ApplyDamage    (DamageInfo: S_DamageInfo)  → (bKilled: bool, DamageApplied: float)
ApplyKnockback (Impulse: Vector, Instigator: Actor)
IsAlive        ()                          → bool
GetHealthRatio ()                          → float          [pure]
```

`ApplyKnockback` est appelée **après** `ApplyDamage`, par l'appelant, jamais depuis `ApplyDamage`.
Raison : le knockback doit s'appliquer même si la cible est morte (un cadavre projeté reste satisfaisant),
et l'appelant sait s'il veut projeter ou non.

**Conséquence** : supprimer les encarts « divergence de signature » de `SPEC_COMBAT §8` et `SPEC_ENEMIES §2`.
Mettre à jour `05_ARCHITECTURE §2`.

---

## Décisions mineures dérivées

| # | Sujet | Décision |
|---|---|---|
| D11 | `ApplySpeedPenalty` | Nom retenu : **`ApplySpeedPenaltyPercent(Percent, Reason)`** |
| D12 | Dispatcher de pénalité | **`OnSpeedPenaltyApplied(OldSpeed, NewSpeed, Percent, Reason)`** |
| D13 | Stat limitante (écran de résultats) | Fonction **`GetLimitingStat()`**, ordre de départage **TIME > KILLS > STYLE > SPEED** |
| D14 | Vitesse comparée au S Rank | **`AverageSpeed`** (c'est elle qui alimente `ScoreSpeed`). Ajouter `TargetAverageSpeed` à `S_RankThresholds` |
| D15 | Toggle debug | **`IA_DebugToggle`** sur **`F3`** — *révisé au J2 : `F1` est le raccourci Wireframe du viewport éditeur (codé en dur, pas dans un `.ini`), il basculait le rendu en fil de fer à chaque appui. `F3` choisi par Louis, atteinte du jeu vérifiée en PIE. Repli si le viewport réagit aussi : `F5` ou `F6`, tous deux testés libres.* |
| D16 | Restart | **`Hold 0.4 s`**, cible technique **< 0.5 s** entre mort et jouable |
| D17 | Raretés au coffre | Couleurs de `PALETTE.md §5` (Common gris, Rare bleu `#3AA8FF`, Epic violet `#B14BFF`) — **pas** de couleur réservée au gameplay |
| D18 | Lettre de rank | Une couleur par rang (`OD_Rank_D..S`), pas magenta systématique |
| D19 | Catalogue SFX | **`SPEC_AUDIO §2` fait foi.** `SPEC_COMBAT` renvoie vers lui, ne nomme plus de sons |
| D20 | Catalogue VFX | **`SPEC_VFX §2` fait foi.** `SPEC_COMBAT` et `04_ROADMAP` renvoient vers lui |
| D21 | Nom du mesh d'arme | **`SM_Weapon_LaserPistol`** (l'asset existe déjà dans `Art_Source/`) |
| D22 | Zone centrale sanctuarisée (HUD) | **40 %** de la largeur, **40 %** de la hauteur |
| D23 | Plannings dans les specs | Les specs planifient **en semaines**. `04_ROADMAP.md` est seul à planifier en jours |
| D24 | `Corpse_LifeSpan` | **Supprimée** — remplacée par `Death_DissolveDuration` (D5) |
| D25 | Préfixes manquants | Ajouter à `06_CONVENTIONS §2` : `SG_` (SaveGame), `MU_` (Music) |
| D26 | Nom de l'upgrade `MaxSpeed` | **« OVERDRIVE »** (pas « HARD CAP »). `SPEC_LOOT_UPGRADES` fait foi sur les noms d'upgrades |
| D27 | Post-process | **Deux porteurs distincts, pas de doublon.** Les blendables **réactifs** (speed lines, aberration, vignette de dégât, flash de dash, outline) sont sur `BP_PlayerCameraManager` — ils suivent le joueur et lisent `MPC_Global`. Le `PostProcessVolume` du niveau (Unbound, Priority 0) ne porte que les **réglages statiques** d'ambiance : exposure, bloom, fog, color grading. Aucun matériau blendable sur le volume |
| D28 | Coffre de loot | **Écran UI plein écran** (`WBP_LootChest`) après `WBP_Results`. `BP_LootChest` est un objet logique, pas un actor placé. Aucune « salle de fin » à construire dans les 8 niveaux |
| D29 | Upgrades max par run | **7** (6 niveaux + Boss 01 ; pas de coffre après le Boss 02, qui termine la run) |
| D30 | Composant hitbox tête | Nom retenu : **`HeadHitbox`**, attaché au socket `head` |
| D31 | Vies | **3 par run** (`Run_MaxLives`), non rechargeables. Compteur au HUD. 0 vie = `RunFailed` |
| D32 | Personnage visible | **Le jeu reste en vue FPS.** Le personnage complet de la key art sert à l'identité visuelle, aux VFX de traversée et à une éventuelle vue 3ᵉ personne post-v1 — **on ne modélise que les bras + l'arme au MVP** (`03_SCOPE_LOCK §3`) |
| D33 | Ciel & atmosphère | `SkyAtmosphere` + `DirectionalLight` + `SkyLight` par niveau, pilotés par `BP_LightingRig` depuis `PDA_WorldData`. Pas de HDRI, pas de Sky Sphere texturée |

---

> ### ℹ️ Numérotation — où sont D34 à D57
>
> **D34 à D57 ont été attribués pendant les J4→J8**, au fil des playtests, mais **rédigés dans
> `04_ROADMAP.md` et `07_TUNING.md`, jamais back-portés ici.** Ce fichier saute donc de D33 à D58.
> Ce n'est pas un trou de numérotation libre : **ces numéros sont pris.** Avant d'en poser un
> nouveau, `grep -rn "D5[0-9]" Docs/` — pas seulement une lecture de ce fichier.
> *(Écart de documentation constaté le 2026-08-20 en posant D58. Le back-port n'est pas fait :
> il n'entrait pas dans le périmètre de la décision du jour.)*

---

## D58 — La chaleur ne bloque plus rien : jauge de discipline de tir, payée en style

*Tranché par Louis le **2026-08-20**, avant l'implémentation du J9. Le modèle à verrou n'a jamais
été construit — c'est un arbitrage de spec, pas un correctif de playtest.*

**Problème** : le modèle spec'é faisait de l'overheat un **verrou de tir** de `Heat_OverheatDuration`
(1,5 s, `07_TUNING §11`). Or `SPEC_COMBAT §1` — la philosophie du combat, et par extension le pilier
n°1 du jeu — pose que *« le combat est un sous-produit du mouvement, **jamais son interruption** »*.
Ce verrou était **la seule interruption du jeu** : à 3000 uu/s, 1,5 s d'arme muette est une éternité,
et la seule réponse rationnelle du joueur est de **s'arrêter de tirer en avance**, c'est-à-dire de
faire de la comptabilité de munitions — précisément l'interdit de `SPEC_COMBAT §1`
(« Munitions = rythme, pas gestion »).

**Décision** : la chaleur devient une **jauge de discipline de tir**. Elle **ne bloque rien**,
elle **nourrit le Style Meter** — dans le mauvais sens.

| Axe | Règle | Clé (`07_TUNING §11`) |
|---|---|---|
| **Montée** | **uniquement les tirs ratés** — un tir dont le trace ne touche aucun acteur `BPI_Damageable`. Un tir qui touche ne chauffe **pas du tout** | `Heat_PerMissedShot` |
| **Puits n°1** | montant **fixe** retiré à chaque **headshot** | `Heat_CoolPerHeadshot` |
| **Puits n°2** | refroidissement **continu** au-dessus d'un seuil de vitesse | `Heat_CoolRateAtSpeed` / `Heat_CoolSpeedThreshold` |
| **Décroissance passive** | **aucune.** Le refroidissement se **mérite** | — |
| **Conséquence** | **perte de style continue** tant que `CurrentHeat >= Heat_WarningThreshold` | `Style_Loss_Heat` (`§14`) |
| **Blocage** | **aucun, jamais.** Ni tir, ni melee, ni mouvement | — |

Ce que ça dit au joueur, en une phrase : **« rate, et ton style fond ; touche et va vite, et tu ne
verras jamais cette jauge. »**

**Le seuil partagé est un choix de design, pas une coïncidence.** `Heat_CoolSpeedThreshold` est
**volontairement la même valeur** que le seuil de `Style_Gain_HighSpeedSustain` (`07_TUNING §14`) :
le joueur n'a **qu'une** règle à retenir — *au-dessus de ce seuil, je gagne du style **et** mon arme
refroidit*. Deux seuils voisins mais distincts auraient produit deux règles à mémoriser pour un gain
de tuning nul. **Les deux valeurs se déplacent ensemble.**

**Options écartées** :

| Option | Pourquoi elle est écartée |
|---|---|
| **Garder le verrou de tir** | Contredit frontalement `SPEC_COMBAT §1`. Seule interruption du jeu. Un joueur qui apprend à ne pas overheat apprend à **moins tirer**, pas à mieux jouer |
| **Canal de score séparé** (une pénalité de score dédiée à la chaleur, hors style) | Ferait vivre **deux multiplicateurs distincts alimentés par les mêmes entrées** — précision et vitesse nourrissent déjà le style. Le joueur aurait deux jauges à arbitrer là où `SPEC_SCORE_RANK §1` exige *« 4 composantes, pas 9 »*, et l'écran de résultats (`§7.3`) désignerait un coupable dans une 5ᵉ colonne qui n'existe pas |
| **Conséquence immédiate de gameplay** (cadence ralentie, dégâts réduits, dispersion au-delà du seuil) | **Écartée par Louis.** C'est une interruption déguisée : elle punit encore le joueur *pendant* l'action au lieu de *sur le bilan*. On **attend le J18** et le Style Meter réel plutôt que d'inventer une punition intermédiaire qu'il faudrait défaire |
| **Supprimer la chaleur entièrement** | Non retenu : la jauge reste le seul retour qui dit *« tu arroses »*, et elle pilote déjà `MPC_Global.HeatRatio` (couleur de l'arme). Le problème était le **verrou**, pas la **mesure** |

**Séquençage — et c'est le point dur.** `BPC_StyleMeter` n'existe qu'au **J18**. Livrer au J9 une
jauge dont l'unique effet arriverait 9 jours plus tard reproduirait exactement le piège
`Laser_TraceRadius` (`04_ROADMAP` J8, `12_PIEGES §6.24`) : **une valeur de tuning qui ne pilote
rien, qu'on croit calibrer et qui ne change rien** — deux chantiers perdus.

Le **J9 livre donc** : la jauge, ses sources, ses puits, `MPC_Global.HeatRatio` (couleur de l'arme,
déjà prévu), **et un affichage provisoire du coût à l'écran** montrant **exactement** la perte qui
s'appliquera au J18 — de la forme `HEAT 82 · STYLE −0.20/s`. **Pas de pourcentage de score
inventé** : on affiche la **grandeur réelle**, jamais une approximation qu'il faudrait défaire.
Le vrai câblage de `Style_Loss_Heat` vers `BPC_StyleMeter` est une **dette datée au J18**,
écrite comme telle dans `04_ROADMAP`.

**`E_HeatState` est conservé tel quel** — l'enum a été saisi **à la main par Louis**, et aucun outil
ne sait créer ou modifier un enum sur ce projet (`12_PIEGES §5.2`). Seule la **sémantique** change :

| Valeur | Sémantique D58 |
|---|---|
| `Cooling` | la chaleur **descend** (headshot encaissé, ou vitesse au-dessus de `Heat_CoolSpeedThreshold`) |
| `Building` | la chaleur **monte** (tir raté) |
| `Warning` | `CurrentHeat >= Heat_WarningThreshold` — **`Style_Loss_Heat` s'applique** |
| `Overheated` | `CurrentHeat >= Heat_Max` — **pénalité de style active au maximum.** Ce n'est **plus** « tir bloqué » |

**Clés devenues `INACTIVE`** (marquées, **jamais supprimées** — convention `Dash_GravityScale` D31,
`BHop_*` D52) : `Heat_PerShot` (remplacée par `Heat_PerMissedShot`), `Heat_DecayRate`,
`Heat_DecayDelay`, `Heat_OverheatDuration`, `Heat_OverheatExitThreshold`,
`Heat_OverheatDecayMultiplier`.
⚠️ **Ces six clés existent comme propriétés de `PDA_WeaponData` et sont renseignées dans
`DA_Weapon_Laser`. Elles y restent, inertes. Aucun Blueprint ne doit les lire.** Ne pas les
supprimer de l'asset : une clé morte effacée revient un jour sous un autre nom.

**R2 est respectée** (`CLAUDE.md`, `03_SCOPE_LOCK`) : cette décision **modifie deux systèmes déjà
planifiés** — la chaleur (J9) et le score/style (J18) — et **n'en ajoute aucun**. Aucune arme,
aucun ennemi, aucun menu, aucune jauge supplémentaire. Le nombre de widgets de HUD est inchangé
(`WBP_HeatBar` existait déjà), le nombre de composants aussi (`BPC_Heat`, `BPC_StyleMeter`).

**Conséquence** : `SPEC_COMBAT §3.1 / §4 / §10 / §12`, `SPEC_SCORE_RANK §4`, `SPEC_UI_HUD §3.3`,
`08_DATA_SCHEMAS §1 et §3`, `07_TUNING §11 et §14` et `04_ROADMAP J9` sont alignés sur ce modèle.
`DA_Weapon_Laser` gagne 4 champs au J9 (`HeatPerMissedShot`, `HeatCoolPerHeadshot`,
`HeatCoolRateAtSpeed`, `HeatCoolSpeedThreshold`) et n'en perd aucun.
**Reste ouvert, signalé et non tranché** : `S_Overheat_Deny` (`SPEC_AUDIO §2`) est le son du clic
refusé pendant un tir bloqué — il n'a plus d'objet, mais son sort relève de `SPEC_AUDIO`, pas de
cette décision.

---

## Journal des arbitrages

| Date | # | Décision | Raison |
|---|---|---|---|
| 2026-08-18 | D1–D25 | Établissement initial | Audit de cohérence de préproduction |
| 2026-08-18 | D26–D30 | Complément | Conflits résiduels remontés pendant la propagation |
| 2026-08-18 | **D1, D2, D3 révisés** | **Changement de DA** (`KEYART_REF_02.png`) : ville blanche en plein jour au lieu du néon nocturne → rendu éclairé, palette refondue. Et arbitrage de Louis sur les vies |
| 2026-08-18 | D31–D33 | Ajouts | Conséquences du changement de DA et du système de vies |
| 2026-08-19 → 20 | D34–D57 | **Rédigés dans `04_ROADMAP.md` / `07_TUNING.md`, pas ici** | Décisions de playtest J4→J8 (dash, wall ride, bunny hop, slide × visée). Numéros **pris** — cf. l'encart de numérotation ci-dessus |
| 2026-08-20 | **D58** | **Le verrou d'overheat est supprimé** : la chaleur devient une jauge de discipline de tir qui ne bloque rien et coûte du style | `SPEC_COMBAT §1` — *le combat ne doit jamais interrompre le mouvement*, et le verrou en était la seule interruption |
| 2026-08-21 | **D59** | Durée de hit-stop « en temps réel » obtenue par un timer monde de durée `RealDuration × Dilation` | Rédigée au J10bis — cf. `04_ROADMAP.md` |
| 2026-08-21 | **D60** | **`Knockback_MinImpulse` garde le décollage, `WallSlam_MinImpactSpeed` garde les dégâts muraux** | Les deux clés existaient et testaient la même chose (`SPEC_COMBAT §7.2` vs `07_TUNING §13`) : deux vérités concurrentes, ce que **R3** interdit. Détail dans `SPEC_COMBAT §7.2` |
| 2026-08-21 | **D61** | **Le knockback décroît en exponentielle** (`Knockback_AirDrag` → `CMC.FallingLateralFriction`) au lieu d'une vitesse constante, et `Melee_Knockback` passe 3500 → 2800 | Retour de Louis manche en main : *« il va beaucoup trop loin »*, *« je veux un vrai impact… il prend très vite de la vitesse mais l'ennemi est grand et lourd donc il freine très vite »*. Une vélocité constante = profil « poids plume » |
| 2026-08-21 | **D62** | **Les 6 clés de knockback/wall slam déménagent de `BPC_KnockbackReceiver` vers `PDA_EnemyData`** ; les variables du composant deviennent des caches non `Instance Editable` | Un acteur déjà posé fige sa copie des défauts d'un composant : mesuré, les 6 Grunts ignoraient le nouveau réglage (`12_PIEGES §5.75`). C'est aussi ce qu'exigeait `10_DEFINITION_OF_DONE §5`. Effet de bord bienvenu : la traînée devient **per-ennemi** |
| 2026-08-21 | **D63** | **La direction du knockback est le YAW seul** (`MakeRotator(0, ControlRotation.Yaw, 0)`), plus la caméra complète ; `Melee_Knockback` 2800 → **4500** | Louis, 2ᵉ playtest : *« quand je l'envoie à la verticale, genre je regarde le ciel, il part méga super haut »*. Nez au zénith, `Impulse.Z = Knockback + KnockbackUp` = 3100 uu/s → apex ~49 m, et `Knockback_AirDrag` ne freine que le latéral. Viser en l'air ne sert à rien : `SPEC_COMBAT §7.3` exclut déjà sols et plafonds du slam. Bénéfice : toute l'impulsion part dans la **distance**, ce qui règle aussi *« pas assez de recul »* |
| 2026-08-21 | **D64** | **Le pitch de visée revient — mais sur l'axe Z SEULEMENT** : `Lift = Melee_KnockbackPitchBoost × sin(Clamp(Pitch, 0°, 90°))`, ajouté à `Melee_KnockbackUp`. `Melee_Knockback` 4500 → **5500** | Louis, 3ᵉ playtest : *« encore un poil plus de force »* et *« un peu plus de verticalité, il rase un peu trop le sol quand on vise haut »*. `D63` avait supprimé toute influence du regard vertical, c'était trop absolu. Les deux axes restent **indépendants** : viser haut **ajoute** du Z sans **retirer** d'horizontale, et le vertical est borné par une clé — donc `D63` ne peut pas revenir |
| 2026-08-21 | **D65** | **La traînée se règle CONTRE le temps de vol, pas seule** : `Knockback_AirDrag` 2.5 → **0.6**, `Melee_KnockbackUp` 300 → **600**, `Melee_Knockback` 5500 → **2700**, `Knockback_MaxFlightTime` 1.2 → **2.5**, `WallSlam_MinImpactSpeed` 900 → **700** | Louis, 4ᵉ playtest, croquis à l'appui : la trajectoire n'était pas une parabole mais « fort à l'horizontale, puis ralentit et monte, puis redescend d'un coup ». Cause : constante de temps horizontale `1/k = 0.4 s` contre un vol de 1.6 s — l'horizontale mourait au premier quart, l'ennemi finissait de monter sur place puis tombait à la verticale. **Règle posée : `1/AirDrag ≥ t_air`** |
| 2026-08-21 | **D66** | **Le hitmarker fond en entrée et en sortie, et la jauge de chaleur se remplit en continu** — les deux pilotés par le `Tick` de leur widget, pas par une `WidgetAnimation` | Demande de Louis (5ᵉ playtest). Aucun toolset MCP ne crée de `WidgetAnimation` (même famille que `SoundCue` au J11 et `AnimBlueprint`) : le `Tick` du widget rend exactement la même chose, se règle par une clé de tuning, et se remplacera par une animation timeline sans toucher aux appelants. `ShowHitmarker` et `SetHeat` gardent leur signature |
| 2026-08-21 | **D67** | **`D5` est renversée : ragdoll `Death_RagdollDuration` PUIS dissolve `Death_DissolveDuration`.** Le ragdoll hérite de la vélocité courante | Demande explicite de Louis. Les 3 coûts qui motivaient le refus sont payés (Physics Asset à 11 sphères) ou neutralisés (capsule `NoCollision` à T+0, `Pawn` et `Weapon` ignorés, corps détruit en 2.0 s). `D4` — hitboxes par `Sphere Collision`, jamais par physics asset — reste entier. Détail dans `D5` révisée |
| 2026-08-21 | **D68** | **`BPI_ScoreEvent.NotifyScoreEvent(EventType: E_StyleEvent, ScorePoints: int, Source: Actor)`** — le « Payload » de `05_ARCHITECTURE §2` est concrétisé en deux champs, sans nouveau struct | `12_PIEGES §5.17` : aucun outil ne crée un `UserDefinedStruct`. Deux champs typés valent mieux qu'un struct que personne ne peut fabriquer, et couvrent tout ce que `§14` demande à un kill |
| 2026-08-21 | **D69** | **Le type de kill se lit dans `S_DamageInfo.Type`, pas dans un drapeau neuf** : `LaserHeadshot → Headshot`, `Melee → MeleeKill`, `WallSlam → WallSlamKill`, sinon `Kill` | L'information existe déjà et elle est **juste** : `BP_LaserWeapon.ProcessHit` pose `LaserHeadshot`, `BPC_KnockbackReceiver.OnOwnerHit` pose `WallSlam` avec le joueur en `Instigator`. Ajouter un second canal, c'est créer une seconde vérité — ce que **R3** interdit |
| 2026-08-21 | **D70** | **Un knockback reçu par un ennemi MORT pousse son ragdoll (`AddImpulse` sur `pelvis`), il n'appelle pas `LaunchCharacter`** | `BPC_Melee` appelle `ApplyDamage` **puis** `ApplyKnockback` (`SPEC_ENEMIES §2`). Sur un mort, le CMC est en `DisableMovement` : `LaunchCharacter` ne fait plus rien et le cadavre tomberait sur place. Le branchement est posé dans `BP_EnemyBase.EventApplyKnockback` (2 nœuds) — **`BPC_KnockbackReceiver`, validé manche en main au J11, n'est pas touché** |
| 2026-08-23 | **D74** | **Le knockback melee est proportionnel à la vitesse du joueur — mais SEULEMENT sa norme horizontale, et autour d'un pivot qui préserve le ressenti déjà validé.** `Mult = Clamp(Lerp(1, HSpeed/Melee_KnockbackSpeedRef, Melee_KnockbackSpeedInfluence), MultMin, MultMax)` appliqué à `Melee_Knockback` seul ; `Melee_KnockbackUp` et le `Lift` de `D64` **ne sont pas touchés**. 4 clés neuves : `Influence = 1.0`, `Ref = 2000`, bornes `[0.5 ; 1.6]` | **Demande de Louis** (2026-08-23) : *« si on le pousse à 1500 uu/s il part beaucoup moins loin qu'à 3000 »*. **Trois contraintes de conception ont dicté la forme**, parce que `Melee_Knockback` sort de **quatre** playtests de calibration (`D61`→`D65`) : (1) `Influence = 0` doit rendre le comportement **bit à bit** — c'est le retour arrière et le contrôle de non-régression ; (2) le pivot est la **croisière réelle mesurée** (*« aux alentours des 1900 2300 »*), donc là où Louis passe son temps le multiplicateur vaut **1** et rien ne change ; (3) **borner des deux côtés** — sans plancher un joueur à l'arrêt annule le knockback, sans plafond un pic de dash sort l'ennemi du niveau. Bénéfice structurel : en ne touchant **que** l'horizontale, `t_air` est inchangé, donc la règle `1/AirDrag ≥ t_air` de **`D65` tient sans recalibrer une seule des cinq valeurs**. Détail et démonstration : `SPEC_COMBAT §7.2`, chiffres : `07_TUNING §12` |
| 2026-08-22 | **D73** | **`BP_PlayerCameraManager` devient le propriétaire unique du FOV, mais PAS du roulis.** Le FOV kick du dash (J5) quitte `FirstPersonCamera` pour le camera manager ; le roulis du wall ride (`D49`) **reste dans la `ControlRotation`** et n'est pas migré. `SPEC_CAMERA_JUICE §3` est donc appliquée à moitié, **volontairement** | **Tranché par Louis au J14.** `§2.1` interdit deux écrivains du FOV : ajouter le FOV par vitesse sans déplacer le kick du dash les ferait se battre chaque frame — la migration du FOV n'est pas un nettoyage, c'est la **condition d'existence** de la feature. Le roulis, lui, n'a **aucun conflit** : rien d'autre n'écrit le roll. Le migrer serait un refactor « pour faire propre » sur du code validé manche en main au J6, ce que **R2** interdit et que **R10** rendrait cher (tilt à rejouer et revalider). Prix assumé et écrit : `§3` (« le roll est écrit dans `BlueprintUpdateCamera` ») reste **fausse dans le jeu** tant qu'un besoin réel — le cumul strafe + slide + wall ride — ne la rend pas nécessaire. Divergence **documentée**, pas dette oubliée |
