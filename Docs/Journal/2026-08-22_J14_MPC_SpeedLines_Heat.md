# Journal — 2026-08-22 — Jour 14 — `MPC_Global`, speed lines, dette J9 de la chaleur

**Temps effectif** : session agent
**Objectif du jour (roadmap)** : `MPC_Global` + speed lines + solder la dette J9 (`HeatRatio` / `OverheatActive`)

> ⚠️ **Rien de ce qui suit n'a été joué.** Tout est sauvegardé sur disque, rien n'est commité (R10).
> La checklist de test est en fin de fichier.

---

## Fait

### A — `MPC_Global`
`Content/OVERDRIVE/Art/Materials/MPC_Global`. **Les 12 paramètres** de `08_DATA_SCHEMAS §6`
(7 scalaires, 5 vecteurs), défauts dans `07_TUNING §16`.
Créé par `MaterialTools.create_parameter_collection`, rempli par `ObjectTools.set_properties` —
contrairement aux `CurveFloat` (`12_PIEGES §5.114`), **rien n'a dû être délégué à Louis** ici.

### B — `PlayerSpeed01` écrit par `BPC_MovementState`, par timer
Deux fonctions neuves, **aucun Tick ajouté** :
- `StartSpeedFXTimer` — `SetTimerByFunctionName("PushSpeedToMPC", SpeedFXPushInterval, looping)`.
  Appelée **une fois**, en fin d'`EventBeginPlay`.
- `PushSpeedToMPC` — `SetScalarParameterValue(MPC_Global, "PlayerSpeed01", MapRangeClamped(HSpeed, Start, Full, 0, 1))`.

`MapRangeClamped` **est** littéralement `Clamp((HSpeed − Start) / (Full − Start), 0, 1)` en un nœud.

Trois variables `Instance Editable`, catégorie `Movement|SpeedFX` : `SpeedLinesStartSpeed` (2500),
`SpeedLinesFullSpeed` (5000), `SpeedFXPushInterval` (0.05).

### C — `PP_SpeedLines`
`Content/OVERDRIVE/Art/PostProcess/PP_SpeedLines`, 32 expressions, `MD_PostProcess`,
`After Tonemapping`, priorité 50. Les cinq contraintes non négociables de `SPEC_CAMERA_JUICE §7.1`
sont dans l'asset : `OD_Navy_Ink` (linéaire), composition **`Multiply`**, traits radiaux depuis le
centre, centre transparent (`CenterRadius = 0.25`), intensité par `PlayerSpeed01`.
Enregistré par `BP_PlayerCameraManager.RegisterBlendables()` (2 variables + 1 fonction + 1 appel
en fin de `ResolveCache`).

### D — Dette J9 : la chaleur — **les deux moitiés**
- **Écriture** : `BPC_Heat.PushHeatToMPC()` (`HeatRatio` = `GetHeatRatio()`, `OverheatActive` =
  `SelectFloat(1, 0, bOverheatActive)`), appelée en fin de `CommitHeat`, **juste après
  `PushToHeatBar`**, même chaîne d'exec, aucune branche entre les deux.
- **Lecture** : `M_Weapon_Base` échantillonne les deux (12 expressions ajoutées, 6 → 18).
  `Lerp(EmissiveColor, HeatColor, HeatRatio)` puis `Lerp(…, OverheatColor, blink × OverheatActive)`.
  À `HeatRatio = 0` la chaîne est **l'identité** : zéro régression sur le rendu actuel de l'arme.

---

## Ce que j'ai mesuré, et comment

> R12. Aucune de ces lignes n'est une relecture de graphe.

| Question | Méthode | Résultat |
|---|---|---|
| Le timer part-il ? La formule calcule-t-elle ? | Variable-sonde `DbgSpeed01` sur `BPC_MovementState`, posée **après** le `SetScalarParameterValue` sur la même chaîne d'exec, lue en PIE sur l'instance de jeu. **Deux points de mesure.** | Seuils `2500/5000`, vitesse 0 → **`0`**. Seuils forcés `−1/0`, vitesse 0 → **`1`**. Sonde retirée, recomptage **6 → 7 → 6** |
| Le `CollectionParameter` résout-il vraiment le paramètre, ou est-ce que ça « compile juste » ? | **Sonde à nom bidon** : `parameterName = "ZZZ_NEXISTE_PAS"` → `recompile` | Échoue avec *« CollectionParameter has invalid parameter »*. Vrai nom → `null`. **Le contraste est la preuve** |
| Le blendable est-il enregistré au runtime ? | `get_properties(FirstPersonCamera, ["postProcessSettings"])` sur l'**instance PIE** | `weightedBlendables = [{weight: 1, object: PP_SpeedLines}]` |
| Les variables neuves survivent-elles au piège `§5.27` ? | Écriture sur `MovementState_GEN_VARIABLE`, recompilation des **deux** BP, relecture **sur l'instance PIE** | `2500 / 5000 / 0.05`. Sans ce geste, `SpeedFXPushInterval` valait **0** et le timer n'aurait jamais démarré |
| L'`EventTick` de `BPC_MovementState` est-il intact ? | Recomptage + relecture DSL avant/après | `EventGraph` **37 → 38**, seul ajout = `CallFunction\|StartSpeedFXTimer` en fin de `BeginPlay`. Le corps de l'`EventTick` est **identique au caractère près** |
| `CommitHeat` est-il intact ? | Recomptage + `assert` | **13 → 14**, seul ajout = `CallFunction\|PushHeattoMPC`. Zéro doublon de `type_id` |

## Ce que je n'ai PAS pu vérifier

**L'aspect. Aucun pixel.** `EditorAppToolset.CaptureViewport` ne rend pas la vue de jeu : ni le HUD,
ni les blendables du composant caméra. J'ai perdu un cycle à croire que l'effet ne marchait pas
avant de m'en apercevoir — deux captures, l'une nominale, l'autre avec l'effet **forcé à pleine
opacité sur tout l'écran**, sont **pixel pour pixel identiques**. Consigné en `12_PIEGES §5.117`.

Donc : ni la densité des traits, ni leur finesse, ni leur opacité, ni la montée ambre de l'arme,
ni le clignotement d'overheat n'ont été vus par qui que ce soit. **C'est entièrement à Louis.**

---

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| `SpeedFX_PushInterval = 0.05 s` — la cadence 20 Hz était imposée par la spec mais **aucune clé ne la portait** | `07_TUNING §16` |
| `LineSharpness = 8`, `CenterFadeEnd = 0.40`, `MaxOpacity = 0.85` — `SPEC_VFX §3.2` demande un `pow()`, un centre vide et une opacité sans les chiffrer | `07_TUNING §16` (`[À CALIBRER]`) |
| `OverheatBlinkHz = 6.0` — aucune spec ne chiffrait la fréquence de clignotement | `07_TUNING §16` (`[À CALIBRER]`) |
| `MPC_Global.SunDirection` par défaut = `(0,0,1,0)` — la doc nomme le paramètre sans définir sa convention | `07_TUNING §16` (`[À CALIBRER]`), à trancher par `BP_LightingRig` |
| Barème de `blendablePriority` par pas de 10, aligné sur l'ordre de `SPEC_VFX §3.2` qui ne donnait aucun chiffre | `07_TUNING §16` |
| Masque central en `SmoothStep`, **pas** `1 − length` : `1 − length` donne un centre **plein**, l'inverse de l'exigence | `SPEC_VFX §3.2` |
| `atan2` normalisé par `1/2π` avant `LineDensity`, sinon « 64 » ne veut pas dire 64 traits mais ~400 | `SPEC_VFX §3.2` + `07_TUNING §16` |
| **Aucune montée d'`EmissiveIntensity` avec la chaleur** — seule la teinte bouge (`SPEC_CAMERA_JUICE §7` : un émissif qui monte se délave) | `SPEC_ART_DIRECTION §6.4.3` |
| Les blendables sont **possédés** par `BP_PlayerCameraManager` mais **enregistrés sur le `CameraComponent`** : `APlayerCameraManager` n'expose rien au BP en UE 5.8 | `SPEC_VFX §3.2`, `SPEC_CAMERA_JUICE §7.1` |
| La référence à `MPC_Global` est un **littéral de pin**, pas une variable — une variable neuve sur un composant naît à `None` sur l'instance parente (`§5.27`), un littéral est immunisé | ce journal |

## Contradictions de doc signalées, **pas contournées**

1. **`SPEC_VFX §3.1` demande un `FInterpTo`** de lissage sur `PlayerSpeed01`. Les trois autres
   sources (`11_ARBITRAGES D9`, `08_DATA_SCHEMAS §6`, `SPEC_CAMERA_JUICE §7`) donnent un **`Clamp`
   sec**. J'ai livré la formule littérale, sans lissage. Risque réel : un escalier de 20 Hz sur les
   traits quand la vitesse change vite. **Arbitrage de Louis**, après playtest.
2. **`SPEC_VFX §3.2` fait piloter l'intensité par `CF_SpeedLinesBySpeed`**, une courbe qui contredit
   la rampe linéaire des trois autres sources — et qui **n'existe pas** comme asset. J'ai suivi la
   majorité. La créer exigerait une saisie manuelle de Louis (`§5.114`). **Arbitrage de Louis.**

## Valeurs modifiées

Aucune valeur existante changée. Uniquement des ajouts, tous listés ci-dessus et dans `07_TUNING §16`.

## Bugs rencontrés

| Bug | Gravité | Corrigé ? |
|---|---|---|
| `PP_SpeedLines` : `float4 × float3` (SceneTexture × Lerp) → matériau non compilable, **et sauvegardé quand même** par `save_assets` | 🟠 | ✅ `ComponentMask` RGB. Consigné `§5.124` |
| Deux captures d'écran identiques malgré un effet forcé à 100 % → j'ai cru le matériau cassé | 🔴 méthode | ✅ Cause = l'outil de capture. Consigné `§5.117` |
| `SpeedFXPushInterval` né à **0** sur le template du composant | 💀 | ✅ Écrit sur le `GEN_VARIABLE`, recompilé, **relu en PIE**. C'est `§5.27`, appliqué cette fois **avant** de faire tester |

## Pièges neufs consignés

`§5.117` (CaptureViewport ne rend pas la vue de jeu) · `§5.118` (lire un scalaire de MPC au runtime :
variable-sonde) · `§5.119` (3 noms de paramètre) · `§5.120` (`Variables|Self-Reference` refusé par
`create_node`) · `§5.121` (`Clamp(Float)`, le `b` qui saute, le pin `exec` d'`IsValid`) ·
`§5.122` (recette `MPC_*`, ✅) · `§5.123` (`parameterId` invisible → sonde à nom bidon) ·
`§5.124` (float4/float3 en post-process, alias de `blendableLocation`).

---

## Checklist de test manuel — pour Louis

> Rien n'est commité. Si quelque chose est cassé, `git checkout` sur les `.uasset` suffit.

### 1. Non-régression d'abord (2 min) — **si ça casse, on arrête là**
- [ ] Le jeu démarre, le mouvement répond comme hier. Sprint / slide / dash / wall ride / bunny hop.
- [ ] **L'arme a exactement la même tête qu'hier** au repos : bande émissive rouge, même intensité.
      C'est le test de l'identité `HeatRatio = 0`. Si l'arme a changé d'aspect sans avoir tiré,
      **dis-le tout de suite**, c'est un bug.
- [ ] Le HUD est intact (crosshair, jauge de chaleur, compteur de vitesse).

### 2. Les speed lines (5 min) — c'est là qu'il faut ton œil
- [ ] Reste immobile : **aucun trait**. Le centre de l'écran est parfaitement propre.
- [ ] Marche : toujours rien (seuil à **2500 uu/s**, soit `SPEED 250` au HUD).
- [ ] Sprint + bunny hop jusqu'à dépasser `SPEED 250` : les traits doivent **apparaître
      progressivement**, sombres, depuis les bords, en épargnant le centre.
- [ ] À `SPEED 500` (5000 uu/s) ils sont au maximum.

  **Ce qu'il faut ressentir** : que ça va vite. Pas « qu'il y a un effet ».
  **Les chiffres à regarder** : le `SPEED` du HUD au moment où les traits deviennent perceptibles.
  S'ils apparaissent trop tard, c'est `SpeedLinesStartSpeed`. S'ils saturent trop tôt, `SpeedLinesFullSpeed`.

  **Ce qui te dit quel curseur bouger** (tous dans `07_TUNING §16`) :
  | Ce que tu vois | Curseur |
  |---|---|
  | Trop agressif, l'image est mangée | `MaxOpacity` (0.85 → 0.5) |
  | Traits trop épais / bouillie | `LineSharpness` (8 → 14) |
  | Traits trop fins, invisibles | `LineSharpness` (8 → 4) |
  | Trop / pas assez de traits | `LineDensity` (64) |
  | Défilement trop rapide, ça scintille | `LineScrollSpeed` (2 → 1) |
  | Ça masque la cible | `CenterRadius` (0.25 → 0.35) |
  | Les traits « sautent » par paliers | ⚠️ **c'est le `FInterpTo` manquant** — dis-le, c'est une contradiction de doc en attente |

- [ ] ⚠️ **Si tu ne vois RIEN à `SPEED 400+`** : je n'ai pas pu voir l'effet, donc ce cas est
      possible. Ordre de diagnostic — 1. ouvre `PP_SpeedLines`, monte `MaxOpacity` à `1` et
      `CenterRadius` à `0.05` : si tu vois enfin quelque chose, c'est un réglage, pas un bug.
      2. Si toujours rien, dis-le-moi : je poserai une sonde sur `PlayerSpeed01`, je ne devinerai pas.

### 3. La chaleur de l'arme (3 min) — la dette J9
- [ ] Tire **9 fois dans un mur** (chaque tir raté = +11 de chaleur, plafond 100).
- [ ] Regarde la **bande émissive de l'arme**, pas la jauge : elle doit virer progressivement du
      **rouge** vers l'**ambre `#FFB020`**, en même temps que la jauge se remplit.
- [ ] À jauge pleine (overheat), la bande doit **clignoter en rouge**, ~6 fois par seconde.
- [ ] Tue un ennemi d'un headshot (−25) ou cours au-dessus de `SPEED 300` : la chaleur redescend,
      **la couleur doit redescendre avec elle**.

  **Ce qu'il faut ressentir** : que l'arme te dit que tu arroses, sans que tu aies à lire la jauge.
  **Curseurs** : `HeatColor`, `OverheatColor`, `OverheatBlinkHz` dans `M_Weapon_Base`
  (groupe `02 - Emissive`) — valeurs et fourchettes dans `07_TUNING §16`.

- [ ] ⚠️ **Si la couleur ne bouge pas du tout** : ouvre `MI_Weapon_Emissive` et vérifie que
      `EmissiveIntensity` vaut bien **8**. À `0`, toute la chaîne est annulée et c'est normal.

### 4. Les deux arbitrages que j'attends de toi
- [ ] **Lissage** : faut-il ajouter le `FInterpTo` que `SPEC_VFX §3.1` demande ? Réponse = ce que tu
      as vu au test 2 (« ça saute » ou « c'est fluide »).
- [ ] **Courbe** : garder la rampe linéaire, ou créer `CF_SpeedLinesBySpeed` ? La courbe te coûterait
      une saisie manuelle de clés (aucun outil ne sait le faire).

---

## Vérifications de fin de journée

- [x] Tous les BP recompilés en `warnings_as_errors`, zéro erreur
      (`BPC_MovementState`, `BPC_Heat`, `BP_PlayerCharacter`, `BP_PlayerCameraManager`)
- [x] Les deux matériaux recompilés sans erreur (`M_Weapon_Base`, `PP_SpeedLines`)
- [x] Tous les assets sauvegardés **et relus sur le disque** (`git status`), pas seulement `is_dirty`
- [x] Échafaudage retiré et **prouvé par recomptage** (`DbgSpeed01` : variable + nœud, 6 → 7 → 6)
- [x] Roadmap cochée, tuning à jour, specs à jour, pièges consignés
- [ ] **3 minutes de jeu réel** → **Louis**
- [ ] **Commit** → **après le retour de Louis** (R10)

---

# Itération 2 — randomisation par trait des speed lines

> Retour de Louis, manche en main, après avoir vu l'effet en jeu :
> *« juste les lignes dans le HUD font un peu trop "propre" elles sont toutes identiques, bien
> droites bien alignées et tout, faudrait un peu de randomisation, qu'on capte un peu plus que
> c'est de l'air quoi »*

**Un seul asset touché : `Content/OVERDRIVE/Art/PostProcess/PP_SpeedLines`.** Rien d'autre.

## Le diagnostic

Le motif était une roue parfaitement régulière : `N` traits identiques, espacement angulaire
constant, même longueur, même épaisseur, même opacité, tous partant du même rayon. Ça se lit comme
une géométrie, pas comme de l'air. Les références montrent l'inverse : longueurs très inégales,
épaisseurs variées, paquets denses et trous, intensités variées.

## Ce que j'ai fait — 32 → 79 expressions

**Le socle** : `Floor(angle × LineDensity + Time × LineScrollSpeed)` donne l'**identifiant du trait**
— exactement l'entier dont `Frac` prenait déjà la partie fractionnaire, donc rien de neuf n'est
calculé. Cinq **hash décorrélés** en sont tirés : `frac(sin(id × K) × 43758.5453)`, avec un `K`
différent par clé (`12.9898 / 78.233 / 37.719 / 93.9898 / 11.135`). Une constante par clé, pas un
hash unique réutilisé : sinon toutes les variations seraient corrélées et on obtiendrait un motif
différent mais toujours régulier.

Point de conception qui compte : **l'identifiant voyage avec le trait**. Comme `Time × LineScrollSpeed`
est *dans* l'identifiant, un trait garde son hash pendant toute sa traversée de l'écran — la
randomisation ne scintille pas, elle défile avec lui.

| # | Ce qui varie | Comment | Clé neuve, défaut |
|---|---|---|---|
| 1 | **Le rayon de départ** (les longueurs inégales — le point n°1 du retour) | `SmoothStep.Min` **et** `.Max` décalés du même montant `hash × jitter` : la largeur du dégradé est préservée, la rampe glisse vers l'extérieur | `LineLengthJitter` = **0.30** |
| 2 | **L'épaisseur** | L'exposant du `pow()` devient `LineSharpness × (1 + (hash×2−1) × jitter)`, borné par `Max(…, 0.25)` | `LineThicknessJitter` = **0.50** |
| 3 | **L'opacité** | Le masque est multiplié par `1 − hash × jitter`, **avant** `PlayerSpeed01` et `MaxOpacity` | `LineOpacityJitter` = **0.50** |
| 4 | **Le décalage angulaire** | Le trait est décalé dans sa cellule : `Frac(u + hash × jitter + …)` → paquets denses et trous | `LineAngleJitter` = **0.60** |
| 5 | **La vitesse de défilement** | Oscillation de phase propre au trait, à `hash × LineScrollSpeed` Hz (0 à 2 Hz) : c'est ce qui fait « respirer » | `LineBreathAmount` = **0.30** |

Toutes dans le groupe **`01 - Speed Lines`**, à côté des sept existantes. Table complète, unités,
bornes et sens de réglage : `07_TUNING §16`.

## Deux décisions de conception, et pourquoi

**Le décalage de rayon est strictement positif.** Un décalage signé ferait démarrer certains traits
**sous** `CenterRadius` et mangerait la zone centrale que `SPEC_CAMERA_JUICE §7.1` déclare
intouchable. Avec un décalage positif, le trait le plus long démarre exactement à `CenterRadius` :
la garantie de la spec tient par construction, et la variété de longueur est la même.

**La respiration est positive `(sin+1)/2`, pas centrée.** Les deux décalages angulaires
(statique + oscillant) s'additionnent dans la même `Frac`. Une oscillation centrée passerait sous
zéro, la `Frac` bouclerait et le trait **se téléporterait** d'une cellule entière (5.625°) au milieu
de son mouvement. Avec une oscillation positive, il suffit de garder
`LineAngleJitter + LineBreathAmount ≤ 1` — défauts à `0.9` — et le saut est impossible.

## Ce que j'ai vérifié, et comment

> R12. Aucune de ces lignes n'est un « j'ai relu le graphe et ça a l'air bon ».

| Question | Méthode | Résultat |
|---|---|---|
| Combien d'expressions, avant et après | `get_expressions` avant / après, `assert` sur le compte de départ | **32 → 79**, exactement les 47 attendues. `is_dirty` valait `false` au départ |
| La topologie écrite est-elle celle que je voulais | Relecture de **tous** les points d'insertion par `get_expression_inputs` (`Power_0.Base/.Exp`, `SmoothStep_0.Min/.Max`, `Multiply_4.A`, les 5 chaînes de hash, la sortie) | **12 points + 5 chaînes : tous OK** |
| Le matériau compile | `MaterialTools.recompile` **avant** `save_assets` (`§5.124`) | `returnValue: null` = compilé |
| Les défauts sont-ils bien dans l'asset | `get_properties` sur les 12 `ScalarParameter` + le `VectorParameter` + les 12 constantes internes, **après** écriture | Les 5 neufs relus à `0.6 / 0.5 / 0.3 / 0.5 / 0.3`, les 7 anciens **inchangés** |
| `Sine` avec `period = 0` fait-il bien `sin(x)` brut | Lecture du **source moteur**, pas une supposition : `MaterialExpressions.cpp:5729` → `Period > 0.0f ? Mul(Input, 2π/Period) : Input` | Confirmé. `period = 0` pour les 5 hash, `period = 1` pour la respiration |
| **Amplitudes à 0 = rendu d'avant, exactement ?** | Émulation Python du graphe **relu dans l'asset** (constantes comprises), comparée à la formule des 32 nœuds. 60 × 60 pixels × 4 temps | **14 400 échantillons, écart max = `0.0`** |
| Les 5 hash sont-ils vraiment décorrélés | Corrélation croisée sur 2 800 identifiants | Toutes les paires à `|r| ≤ 0.04`, moyennes `0.493`–`0.503`, plage `[0 ; 1[` |
| L'asset est-il sur le disque | `save_assets` → `is_dirty` → `git status` + `ls` | `PP_SpeedLines.uasset`, 45 917 o, `is_dirty = false`. **Seul asset touché** |
| La dépendance au `MPC_*` survit-elle | `get_dependencies` | `["/Game/OVERDRIVE/Art/Materials/MPC_Global"]` |

## Ce que je n'ai PAS pu vérifier

**L'aspect. Toujours aucun pixel** (`§5.117`). Je n'ai pas vu ces traits, et je ne prétends pas
le contraire. Le réglage des cinq amplitudes est **entièrement** à l'œil de Louis.

## La question de la couleur — rapport, sans correction

Louis a signalé que sur sa capture les traits paraissent **plus clairs que le ciel bleu**, ce qui
contredirait `SPEC_CAMERA_JUICE §7.1`. **Chaîne tracée dans l'asset, pas devinée** :

```
MP_EmissiveColor  <-  Multiply_6
Multiply_6        =   ComponentMask_2 (SceneTexture.Color, RGB)  x  LinearInterpolate_0
LinearInterpolate_0.A      =  Constant3Vector_0  =  (1, 1, 1)          <- blanc pur
LinearInterpolate_0.B      =  VectorParameter_0  =  LineColor  =  (0.01096, 0.008568, 0.029557)
LinearInterpolate_0.Alpha  =  Multiply_5  =  masque x PlayerSpeed01 x MaxOpacity  dans [0 ; 0.85]
```

**Conclusion : la chaîne assombrit, elle ne peut pas éclaircir.** Le `Lerp` interpole entre du blanc
pur et une couleur dont les trois composantes sont `< 0.03` ; avec `Alpha` dans `[0 ; 0.85]`, chaque
composante du résultat est **≤ 1**. Ce facteur entre dans un `Multiply` avec la couleur de scène :
le pixel de sortie est donc **toujours ≤ au pixel d'entrée**. Un trait ne peut pas être plus clair
que ce qu'il recouvre — c'est une propriété arithmétique, pas un réglage. `§7.1` est respecté :
composition `Multiply`, `OD_Navy_Ink` linéaire, centre transparent. **Rien corrigé, rien à corriger.**

Deux lectures possibles de ce que Louis a vu, **annoncées comme hypothèses** :
1. artefact de compression de la capture (bandes sombres fines sur ciel uni = terrain de jeu du JPEG) ;
2. plus intéressante — avec `pow(frac, 8)`, le trait est un **bord dur** suivi d'un dégradé ; l'œil
   peut lire les **intervalles clairs intacts** comme étant « les lignes ». Si c'est ça, la
   randomisation de l'itération 2 y répond déjà, en cassant la régularité qui produit cette lecture.

Aucune de ces deux hypothèses n'est appuyée par une mesure. **Si Louis voit encore des traits clairs
après ce passage, c'est mesurable** : `LineColor` à noir pur et `MaxOpacity` à `1` doivent donner du
noir. Si ça donne du clair, la cause est ailleurs que dans ce matériau, et je la chercherai à la sonde.

## Checklist de test — itération 2

> Toujours rien de commité.

### 1. Le retour arrière, d'abord (1 min)
- [ ] Ouvre `PP_SpeedLines`, mets les **cinq** `*Jitter` / `LineBreathAmount` à **`0`**.
      Tu dois retrouver **exactement** la roue régulière d'hier. Si ce n'est pas le cas, dis-le :
      j'ai prouvé l'identité en arithmétique, pas au pixel.
- [ ] Remets-les à `0.6 / 0.5 / 0.3 / 0.5 / 0.3`.

### 2. Est-ce que ça se lit comme de l'air ? (5 min) — **c'est la seule question**
Sprint + bunny hop au-dessus de `SPEED 250`, puis regarde, sans analyser :
- [ ] Les traits ont-ils des **longueurs franchement différentes** ? Certains doivent plonger loin
      vers le centre, d'autres rester collés au bord.
- [ ] Y a-t-il des **paquets et des trous**, ou est-ce encore un espacement régulier ?
- [ ] Est-ce que ça **respire**, ou est-ce que ça défile en bloc ?
- [ ] **Le centre est-il toujours propre ?** Aucun trait ne doit entrer dans le disque central.
      Si un seul y entre, c'est un bug de ma part, pas un réglage — dis-le.

### 3. Le curseur à bouger selon ce que tu vois
| Ce que tu vois | Curseur (`07_TUNING §16`) |
|---|---|
| Encore trop régulier, trop « propre » | `LineAngleJitter` (0.6 → 0.9) — mais garder `Angle + Breath ≤ 1` |
| Les longueurs se ressemblent encore | `LineLengthJitter` (0.3 → 0.5) |
| Pas assez de contraste fin/gros | `LineThicknessJitter` (0.5 → 0.8, **jamais ≥ 1**) |
| Trop de traits fantômes, trop peu marqués | `LineOpacityJitter` (0.5 → 0.25) |
| Ça grouille / ça scintille | `LineBreathAmount` (0.3 → 0.1) |
| Un trait « saute » d'un coup sur le côté | ⚠️ `LineAngleJitter + LineBreathAmount > 1` — redescends sous 1 |
| C'est trop bruité, on ne lit plus rien | Baisse `LineDensity` (64 → 40) avant de toucher aux jitters |

### 4. Ce qui reste ton arbitrage
- [ ] Les cinq amplitudes par défaut. Je les ai posées à l'aveugle, sans jamais voir l'effet.
- [ ] La question de la couleur ci-dessus : la chaîne **assombrit**, c'est démontré. Si ton œil dit
      encore le contraire en jeu, fais le test `LineColor` = noir / `MaxOpacity` = 1.
