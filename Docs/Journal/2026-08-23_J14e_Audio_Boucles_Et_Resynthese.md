# Journal — 2026-08-23 — J14e — Le vent, les boucles, et deux sons qui contredisaient leur fiche

**Branche** : `feat/j14-juice` (aucun `git switch`, aucun commit)
**Objectif du jour (roadmap)** : finir l'audio du J14 — resynthèse des 2 échantillons refusés au J11,
les 4 boucles (`§8.3 r4`), et `S_Dash_Ready`.

> ⚠️ **Je ne peux pas écouter.** Tout ce qui suit est *mesuré* — `analyze.py` sur les WAV, lecture
> pin par pin des graphes, relevés sur l'instance PIE. Aucune de ces mesures ne dit qu'un son est
> **bon** (R8). Le verdict est celui de Louis, manche en main.

---

## Tâche 1 — Deux échantillons refaits

### `S_Jump` — la cause du « sec » n'était pas celle qu'on croyait

La fiche de `SPEC_AUDIO §2.1` dit « attaque douce », le paramètre `attack` du synthé disait `0.008`,
et le fichier livré montait à −6 dB de sa crête en **0.4 ms**. Les trois se contredisent.

**C'est `trim` qui mangeait l'attaque.** Une rampe linéaire de 8 ms passe sous −60 dBFS de la crête
pendant ses 8 premières microsecondes ; `trim(thresh_db=-60)` coupe donc **toute la montée**, et le
WAV exporté commence à pleine puissance. Le paramètre était bon, l'export l'annulait.

C'est un cas de la première règle du registre des pièges — l'outil n'a rien signalé, et le paramètre
qu'on relit dans le code source du synthé **n'est pas** ce qui se trouve dans le fichier.

| Mesure | avant | après | Levier |
|---|---|---|---|
| centroïde | 2166 Hz | **1167 Hz** | balayage `1600→700` devenu `980→330 Hz`, bande `3.0 → 2.4` |
| énergie > 4 kHz | 11.8 % | **4.1 %** | idem |
| montée à −6 dB | 0.4 ms | **11.7 ms** | `trim_out=False` **+** attaque `8 → 24 ms` |
| crête | −3.4 dBFS | **−8.5 dBFS** | champ `gain = −5 dB` (voir ci-dessous) |

Repères : `S_Land_Light` (validé) a un centroïde de **780 Hz**, `S_Slide_Start` (validé) monte en
**10.1 ms**. Le saut est maintenant dans la même famille qu'eux, alors qu'il en était l'exception.

### `S_WallRide_Enter` — viser la matière, et surtout la boucle qui suit

Ancien contenu : un claquement bandé 1800–8000 Hz à amplitude 1.35, plus 4 partiels à `tau ≤ 45 ms`
et amplitude 0.42 qui mouraient sous le transitoire. Mesure : centroïde 2714 Hz, facteur de crête
20 dB, 17 % d'énergie au-dessus de 4 kHz. Autrement dit : **un impact, et rien d'autre.**

Or « je m'accroche » n'est pas un impact — c'est un contact **qui dure**. Quatre couches :

| Couche | Rôle |
|---|---|
| `clack` | le contact. Descendu à 700–4500 Hz, amplitude 1.35 → 0.90 : il ne doit plus écraser le reste |
| `body` | **neuf** — le poids du corps qui arrive, sweep 260 → 150 Hz |
| `res` | le mur qui résonne. Partiels descendus à 430/640/950/1380 Hz, `tau` 2 à 3× plus longs : du béton, plus de la ferraille |
| `scuff` | **neuf, et c'est lui qui porte l'information** — un frottement dont l'enveloppe **monte** sur 45 ms après l'impact, résonné sur **980 et 1520 Hz** |

Ces deux fréquences ne sont pas choisies à l'oreille : ce sont les **pics exacts de
`S_WallRide_Loop`** (`peaks = (980, 1520, 2290)` dans le dict `P`). Le one-shot **se résout donc dans
le timbre de la boucle** qui démarre au même instant. Mesure du résultat : centroïde **1822 Hz**,
contre **1965 Hz** pour la boucle. Les deux sons sont désormais dans la même bande — c'est
littéralement ça, s'accrocher à quelque chose.

### Le champ `gain` — et pourquoi il est provisoire

`SPEC_AUDIO §7` impose de normaliser chaque échantillon à −3 dBFS ; la colonne « dB » de `§2` est
censée vivre dans la **Sound Class**. Sauf qu'aucune `SCL_*` n'existe : la livraison d'infra mix de
la semaine 1 n'a pas eu lieu. Il n'y a donc **aucun porteur** pour l'écart de niveau, et les 50 sons
du jeu se jouent tous au même volume — ce qui explique mot pour mot « un peu trop trop fort ».

`_e()` accepte maintenant un `gain` appliqué **après** normalisation, valant
`dB_du_son − dB_du_son_le_plus_fort_de_sa_famille`. Pour `S_Jump` : `−8 − (−3) = −5 dB`.

> ⚠️ **Le jour où les `SCL_*` arrivent, ces gains repassent à 0.** Deux porteurs du même écart, ce
> serait exactement la double vérité que R3 existe pour empêcher. C'est écrit dans la docstring de
> `_e()` et dans `SPEC_AUDIO §2.1`, aux deux endroits où quelqu'un le lira.

`audition.py` a été corrigé en conséquence (`DB_MOVE["jump"]` passe de `−8` à `−3`), sinon le montage
d'écoute compterait l'écart deux fois et ferait entendre un saut à −13 dB que le jeu ne joue pas.

---

## Tâche 2 — Les 4 boucles et `S_Dash_Ready`

### Ce que j'ai refusé de faire

`SPEC_AUDIO §5` décrit le vent comme un `MS_Wind_Speed` alimenté par un timer 20 Hz **dans
`BPC_MovementState`**. Ce MetaSound n'existe pas et aucun outil MCP n'en crée. Deux options :
ajouter un second timer dans `BPC_MovementState`, ou brancher sur un dispatcher existant.

**`OnSpeedChanged(NewSpeed, Delta)` existe depuis le J2** et diffuse dès que la vitesse bouge de plus
de `SpeedBroadcastMinDelta` (1 uu/s). C'est **strictement mieux** qu'un timer : zéro appel quand la
vitesse est stable, et une résolution meilleure que 20 Hz quand elle change. Et surtout, ça reconduit
la vertu du J11 : **`BPC_MovementState`, `BPC_Slide` et `BPC_WallRide` n'ont reçu aucune
modification.**

Le jour où `MS_Wind_Speed` arrivera, c'est `UpdateWind` — **une seule fonction** — qui remplacera son
`SetVolumeMultiplier` par un `SetFloatParameter`.

### Le chiffre qui décide du vent : 1800 → 3000

Louis, manche en main aujourd'hui : croisière réelle **1900–2300 uu/s**, *« 3000 c'est déjà
beaucoup »*. Un vent calé sur 2500–5000 (les valeurs « naturelles » qu'on aurait recopiées des
anciennes speed lines) **ne s'entendrait jamais monter** pendant la conduite normale. C'est
exactement l'erreur qu'il a fallu défaire aujourd'hui sur les speed lines et le FOV.

| `HSpeed` | `Wind01` | couche basse | couche haute |
|---|---|---|---|
| 0 | 0.00 | 0.050 | 0.000 |
| 1900 (croisière basse) | 0.08 | 0.129 | 0.004 |
| 2300 (croisière haute) | 0.42 | 0.446 | 0.104 |
| 3000 (plein effet) | 1.00 | 1.000 | 0.600 |
| 4000+ (dash) | plafond | 1.000 | 0.600 |

La couche 3–6 kHz suit **`Wind01²`**, pas `Wind01` : elle n'apparaît que dans le haut du registre,
ce qui est précisément le rôle que `§4.2` lui donne. À mi-course elle ne vaut que 25 % de son maximum.

### Architecture — 11 fonctions, et pas une ligne de DSL

Les 4 `AudioComponent` naissent au `BeginPlay` de `BPC_PlayerAudio` par **`CreateSound2D`**, pas
`SpawnSound2D` : `Spawn` démarre la lecture, or slide et wall ride doivent rester **muets** jusqu'à
leur fondu. Les deux couches de vent, elles, sont jouées immédiatement à volume 0 et ne s'arrêtent
plus jamais (`§5` : « 1 seule instance, vit toute la run »). `EventEndPlay` → `StopLoops` → `Stop` +
`DestroyComponent` sur les quatre : `§8.3 r5`, aucune boucle orpheline.

**Le slide et le wall ride ne créent aucune route neuve dans `BP_PlayerCharacter`.** Leurs boucles
démarrent depuis l'intérieur de `PlaySlideStart` / `PlaySlideEnd` / `PlayWallRideEnter`, qui étaient
déjà branchées au bon endroit depuis le J11. Un son d'entrée et sa boucle sont **le même
événement** ; les router deux fois, c'est se garantir un jour où l'un part sans l'autre.

Trois routes seulement ont été ajoutées (66 → 74 nœuds) : `OnSpeedChanged → UpdateWind`,
`OnDashRecharged → PlayDashReady`, et `Switch(OldState) → WallRiding → StopWallRideLoop` — cette
dernière parce que `BPC_WallRide` n'expose **pas** de `OnWallRideEnded`, et que le switch sur
l'ancien état existait déjà (il portait `PlaySlideEnd`).

### `BPC_Dash` — le composant le plus retravaillé du projet

Un dispatcher ajouté, deux nœuds, **une** connexion existante re-routée.

```
AVANT : FunctionEntry ──► SetDashCharges ──► SetChargeTimer
APRÈS : FunctionEntry ──► Branch ──true──► CallOnDashRecharged ──┐
                              └──false─────────────────────────► SetDashCharges ──► SetChargeTimer
```

> ⚠️ **Le `Branch` est AVANT les deux `Set`, et ce n'est pas un choix esthétique.** Sa condition est
> la sortie du `AND` existant, alimenté par une chaîne de nœuds **purs** qui lisent `DashCharges` et
> `ChargeTimer`. Un nœud pur est évalué **quand sa sortie est tirée**. Placé après les `Set`, le
> `Branch` aurait relu `ChargeTimer` **remis à `Dash_Cooldown`** → condition toujours fausse → le son
> ne serait **jamais** parti, sans une seule erreur de compilation. C'est `12_PIEGES §2.3b`, qui a
> déjà tué le slide au J4 et `ResumeSlideIfNeeded` au J5.

La contrepartie assumée : le dispatcher part **avant** que la charge soit créditée. C'est dans la
même exécution synchrone, donc aucun décalage temporel, et l'unique auditeur est le son.

---

## Ce que j'ai vérifié, et comment

| Question | Mesure | Résultat |
|---|---|---|
| Les 4 composants existent-ils, avec les bons sons ? | `get_properties` sur l'instance PIE | 4 `AudioComponent`, 4 bons `SoundWave` |
| Fuient-ils au respawn ? | comptage après ~15 respawns | **exactement 4**, jamais plus |
| Les boucles bouclent-elles ? | `bLooping` sur les 4 `SoundWave` | était **`false`** → posé `true`, relu |
| Le vent réagit-il vraiment ? | 2 points en PIE (`§5.118`) | `Wind01=0` → `0.0500 / 0.0000` ✓ · `Wind01=0.2857` → `0.3214 / 0.0490` ✓ |
| La couche haute est-elle bien au carré ? | même relevé | `0.0490` mesuré vs `0.171` qu'aurait donné du linéaire |
| Le câblage de `BP_PlayerCharacter` ? | lecture **pin par pin** | 3 `self` alimentés **directement** par `GetPlayerAudio`, aucun nœud intercalé (`§2.21`) |
| Non-régression de l'input ? | contrôle sur les pins, pas au DSL | les 9 `EnhancedInputAction` gardent exactement leurs sorties exec |
| Non-régression de `BPC_Dash` ? | recomptage des **18** graphes | seul `UpdateCharges` a bougé (22 → 24) |
| Les défauts sont-ils sur tous les porteurs ? | `§5.127` | CDO **et** `PlayerAudio_GEN_VARIABLE`, relus ; `find_actors` confirme **0** `BP_PlayerCharacter` posé en niveau |

### Ce que je n'ai PAS pu vérifier

- **Le son.** Je ne peux pas écouter. Ni les timbres refaits, ni les fondus, ni si le vent est
  agréable ou fatigant.
- **Les boucles de slide et de wall ride en fonctionnement.** Aucun moyen headless de déclencher un
  slide (`PressKey` n'atteint pas `IMC_Gameplay`, et une boucle de mouvement ne se déclenche pas par
  `set_properties`). Ce qui est prouvé : le composant existe, le son est assigné, `bLooping = true`,
  et `PlaySlideStart` appelle bien `StartSlideLoop`. Ce qui ne l'est pas : que `FadeIn` s'entende.
  La chaîne `IsValid → appel sur AudioComponent` est **la même** que celle du vent, qui, elle, est
  mesurée.
- **`S_Dash_Ready` en jeu.** Le dispatcher part sur la bonne condition, lue au bon moment ; qu'un
  dash réel le déclenche demande un dash réel.

---

## Décisions prises

| Décision | Fichier de doc mis à jour |
|---|---|
| Le vent est alimenté par `OnSpeedChanged`, pas par un timer neuf dans `BPC_MovementState` | `SPEC_AUDIO §8.2b`, `07_TUNING §16` |
| Seuils du vent **1800 / 3000**, calés sur la croisière réelle et non sur `Speed_HardCap` | `07_TUNING §16` |
| La couche haute du vent suit `Wind01²` | `07_TUNING §16`, `SPEC_AUDIO §8.2b` |
| Les boucles de slide / wall ride sont lancées **depuis** les `Play*` existantes, pas par une route neuve | `SPEC_AUDIO §8.2b` |
| `CreateSound2D` (et non `Spawn`) pour les 4 boucles | `SPEC_AUDIO §8.2b` |
| Champ `gain` dans le catalogue de synthèse, **provisoire** jusqu'aux `SCL_*` | `SPEC_AUDIO §2.1` + docstring de `_e()` |
| Les nouvelles variables de `BPC_PlayerAudio` sont nommées **sans underscore** (les deux du J11 gardent le leur) | `07_TUNING §16` |

## Valeurs modifiées

Aucune valeur existante touchée. **Ajouts** — 9 clés sur `BPC_PlayerAudio`, catégorie `Audio|Tuning`,
toutes `[À CALIBRER]`, détail dans `07_TUNING §16` :
`AudioWindStartSpeed 1800` · `AudioWindFullSpeed 3000` · `AudioWindVolumeMin 0.05` ·
`AudioWindVolumeMax 1.0` · `AudioWindHighVolumeMax 0.6` · `AudioLoopFadeIn 0.08` ·
`AudioLoopFadeOut 0.15` · `AudioSlideLoopVolume 1.0` · `AudioWallRideLoopVolume 1.0`.

Et **4 assets** `SoundWave` passés à `bLooping = true`.

## Comptes de nœuds

| Blueprint | Graphe | Avant | Après |
|---|---|---|---|
| `BPC_Dash` | `UpdateCharges` | 22 | **24** |
| `BPC_Dash` | les 17 autres graphes | — | **inchangés** |
| `BP_PlayerCharacter` | `EventGraph` | 66 | **74** |
| `BP_PlayerCharacter` | les 12 fonctions | — | **inchangées** |
| `BPC_PlayerAudio` | `PlaySlideStart` / `PlaySlideEnd` / `PlayWallRideEnter` | 4 / 4 / 4 | **5 / 5 / 5** |
| `BPC_PlayerAudio` | `EventGraph` | 0 | **4** |
| `BPC_PlayerAudio` | 11 fonctions neuves | — | `InitLoops` 20 · `UpdateWind` 20 · `StopLoops` 9 · `FadeLoopIn` 6 · `FadeLoopOut` 4 · `KillLoop` 4 · `PlayDashReady` 4 · `StartSlideLoop` 4 · `StartWallRideLoop` 4 · `StopSlideLoop` 3 · `StopWallRideLoop` 3 |

Les 3 Blueprints compilent en `warnings_as_errors`, zéro warning.

## Bugs / pièges rencontrés

| Piège | Gravité | Consigné |
|---|---|---|
| `set_properties` n'applique que **la première** propriété sur une instance PIE — retourne `True` | 💀 | `§5.137` |
| Un `type_id` listé deux fois est une surcharge ; `declaring_class` tranche, et seul `create_node` l'accepte | 🔴 | `§5.138` |
| Aucun outil MCP n'importe ni ne réimporte, et l'auto-réimport d'UE ne se déclenche pas | 🔴 | `§5.139` |
| Un `SoundWave` importé naît `bLooping = false` — une « boucle » joue une fois puis se tait | 🔴 | `§5.140` |
| Deux interpréteurs Python, un seul porte `numpy`/`scipy` | 🟠 | `§5.141` |
| Une sonde PIE dont le pawn est recréé entre l'armement et la mesure rend un `0` crédible et faux | 🟠 | `§5.142` |

**Celui qui a coûté le plus cher est `§5.142`**, et il mérite un mot. Cinq mesures d'affilée du
volume du vent ont rendu `0.0000`, et j'ai commencé à écrire que la chaîne était morte. L'indice
était sous mes yeux depuis le début : **le nom du composant mesuré changeait à chaque appel**
(`AudioComponent_0` → `_24` → `_60` → `_244`). Le joueur mourait en boucle dans le vide et ses
composants étaient reconstruits entre l'armement de la sonde et sa lecture. La parade tient en une
ligne : **imprimer l'identité de l'objet mesuré à côté de la mesure**, et refuser toute conclusion
si elle a changé.

Le second, `§5.137`, m'a fait rédiger à moitié une hypothèse fausse (« `set_properties` refuse la
valeur 0 »). C'est un A/B en inversant l'ordre des clés du dict qui l'a démentie : ce n'est pas la
valeur, c'est **le rang** dans le payload.

## Échafaudages

**Tout retiré, et prouvé.** Les sondes vivaient uniquement sur l'instance PIE
(`speedBroadcastMinDelta = −1`, seuils du vent déplacés) : remises à `1.0` / `1800` / `3000` et
**relues**, PIE arrêtée. Le graphe `ZZScratch`, créé pour sonder les noms de pins sans instancier de
nœuds temporaires dans un graphe validé (`§2.12`), a été supprimé — `BPC_PlayerAudio` porte 21
graphes, aucun `ZZ*`. Aucun `PrintString` posé.

---

## 🖐️ Geste manuel dû à Louis — sans lui, tu entends encore les anciens sons

Aucun toolset MCP ne sait réimporter (`§5.139`), et l'auto-réimport d'UE ne s'est pas déclenché — je
l'ai mesuré, la `duration` des `SoundWave` n'a pas bougé deux minutes après l'écrasement des fichiers.

1. Content Browser → `Content/OVERDRIVE/Audio/SFX/Movement/`
2. Sélectionner **`S_Jump_01`, `S_Jump_02`, `S_Jump_03`, `S_WallRide_Enter_01`, `S_WallRide_Enter_02`**
3. Clic droit → **Reimport** → sauvegarder

**Comment savoir que ça a marché** — la durée affichée doit passer à :

| Asset | avant | après |
|---|---|---|
| `S_Jump_01` / `_02` / `_03` | 0.115 / 0.107 / 0.127 s | **0.155 / 0.144 / 0.169 s** |
| `S_WallRide_Enter_01` / `_02` | 0.179 / 0.164 s | **0.220 / 0.202 s** |

Les deux copies du WAV (`Art_Source/Audio/out/Movement/` et `Content/.../Movement/`) sont à jour,
donc le `Reimport` lira une source saine quel que soit le chemin enregistré (`§5.86`).

Une écoute hors moteur est également disponible sans rien réimporter :
**`Art_Source/Audio/out/_AUDITION_MOUVEMENT.wav`** — 10.5 s de course simulée, saut → atterrissage →
dash → slide complet → wall ride complet, avec le vent dessous et les dB relatifs de `§2` appliqués.

---

## Checklist de test manuel (R8) — dans cet ordre

**1. Le saut, d'abord — c'est le son le plus fréquent du jeu**
Sauter 10 fois de suite en marchant. Il doit **se faire oublier**. S'il attire encore l'attention :
- trop fort → `Audio_MovementVolume`, ou dis-le et je descends le `gain` de `−5` à `−7` dB ;
- toujours sec ou aigu → c'est le timbre, je regénère (l'attaque est à 24 ms, je peux aller à 35).

**2. Le wall ride — la question précise**
Accroche-toi à un mur et **reste dessus 2 secondes**. La question n'est pas « le son est-il joli »
mais : **entends-tu que l'accroche et la boucle sont la même matière**, ou entends-tu deux sons
collés bout à bout ? C'est exactement ce que la resynthèse visait, et c'est la seule chose que ma
mesure de centroïde (1822 vs 1965 Hz) *suggère* sans la prouver.

**3. Le vent — le point le plus important du lot**
Prends de la vitesse progressivement, sans dash, et écoute **quand** le vent commence à monter.
- S'il ne monte qu'au dash → les seuils sont encore trop hauts, dis-moi à quelle vitesse tu voudrais
  l'entendre démarrer.
- S'il souffle déjà en marchant → baisse `AudioWindVolumeMin` (0.05).
- S'il devient envahissant en croisière → baisse `AudioWindVolumeMax` (1.0), pas les seuils.
- Si le sifflement aigu apparaît trop tôt ou trop tard → `AudioWindHighVolumeMax` (0.6) ; il suit le
  **carré** de la montée, donc il est déjà volontairement tardif.
- **Prends un dégât en pleine vitesse** : `SPEC_AUDIO §5` veut que le vent se coupe brutalement.
  **Ce n'est PAS implémenté** (`HurtDuck` demande un MetaSound). Dis-moi si ça manque.

**4. Slide et wall ride — les fondus**
Un slide court (0.3 s) et un slide long (1 s). Le fondu d'entrée est à 80 ms, la sortie à 150 ms.
Si la boucle « claque » en démarrant → monte `AudioLoopFadeIn`. Si elle traîne après le slide →
baisse `AudioLoopFadeOut`. Si tu entends un **clic périodique** toutes les 2 s, c'est le raccord de
la boucle et c'est moi qui dois la regénérer (mesuré au centile 78, donc théoriquement propre).

**5. `S_Dash_Ready`**
Dash, attends la recharge sans bouger, écoute le double bip. **Il doit arriver pile au moment où le
dash redevient possible** — s'il arrive en avance ou en retard, c'est un vrai bug, dis-le-moi.
Enchaîne ensuite 5 dashs : le bip devient-il fatigant ? À −14 dB il ne devrait pas.

**6. Non-régression — le point que je surveille le plus**
Le dash lui-même doit être **exactement** comme hier : mêmes charges, même cooldown, même vitesse de
sortie. J'ai touché `UpdateCharges`. Si quoi que ce soit change dans le *feeling* du dash, arrête et
dis-le — c'est prioritaire sur tout le reste de ce lot.

**7. Fuites**
En fin de session : console → `au.Debug.SoundWaves 1`. Aucune boucle ne doit tourner après une mort
ou un changement de niveau.

---

## Vérifications de fin de journée

- [x] Les 3 Blueprints recompilés en `warnings_as_errors` — zéro warning
- [x] Assets sauvegardés, puis relus **sur le disque** (`git status` + relecture des propriétés)
- [x] Non-régression de l'input contrôlée **sur les pins**
- [x] Non-régression de `BPC_Dash` prouvée par recomptage des 18 graphes
- [x] Échafaudages retirés et le retrait prouvé
- [x] Roadmap cochée (J14e), `07_TUNING §16` et `SPEC_AUDIO §2.1` / `§8.2b` à jour
- [x] 6 pièges consignés (`§5.137` → `§5.142`)
- [ ] **Réimport des 5 WAV — geste manuel de Louis**
- [ ] 3 minutes de jeu réel — **à faire par Louis**
- [ ] Commit — **interdit tant que Louis n'a pas joué (R10)**
