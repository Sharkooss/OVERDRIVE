# Journal — 2026-08-23 (J14b) — Cinq systèmes Niagara, et le matériau qui les rend visibles

**Objectif de la session** : les 5 `NS_*` restants du J14 (`NS_Muzzle`, `NS_LaserImpact`,
`NS_Headshot`, `NS_EnemyDeath`, `NS_Dash`), créés et câblés sur leurs déclencheurs.

**Ce que la session est réellement** : les 5 systèmes sont livrés et câblés — **plus un master
matériau qui n'était pas au programme et sans lequel les 5 auraient été invisibles.**

> ⚠️ **Rien n'a tourné en PIE.** Tout ce qui suit est vérifié dans l'éditeur : compilation Niagara,
> `GetStackIssues`, relecture de chaque input écrit, recomptage de nœuds, valeurs relues sur les CDO
> **et** sur les templates d'instance, graphe de dépendances, tailles sur disque, état `dirty`.
> **Aucune de ces preuves ne dit qu'un pixel s'affiche.** `12_PIEGES §5.117` : l'outil de capture ne
> rend pas la vue de jeu. Je n'ai vu aucun de ces effets.

---

## La première minute : l'éditeur était ouvert et pourtant injoignable

`ConnectionRefused` sur `127.0.0.1:8000`, alors que `tasklist` montrait un `UnrealEditor.exe` de
2 Go et que `bAutoStartServer=True` était bien dans la config. Le mémo de récupération de connexion
dit « vérifier ce réglage avant tout » — le suivre m'aurait fait tourner en rond.

Ce qui a tranché en trente secondes : `Saved/Logs/OVERDRIVE.log` se terminait par `Log file closed`
à **00:32**, alors qu'un log **moteur** (`%LOCALAPPDATA%/UnrealEngine/5.8/…/Unreal.log`) tickait
encore. L'éditeur avait été lancé **sans argument `.uproject`** : il était sur le **project browser**.
Aucun projet chargé, donc aucun réglage de projet appliqué, donc aucun port. Relancé avec le chemin
du `.uproject`, branche vérifiée avant (`R11`), port ouvert en 30 s. → `12_PIEGES §5.129`.

## Le risque a été levé avant d'écrire, encore une fois — et il n'était pas où je le cherchais

Le risque annoncé était « l'API Niagara sait-elle écrire ? ». Elle sait : la recette du J14 marche
telle quelle, `GetEmitterTopology` donne les vrais noms de modules et d'inputs, et
`SetStackInputData` accepte aussi bien un littéral qu'un lien vers un `User.*`.

Le vrai risque était ailleurs. Avant de créer le premier système, j'ai lu le `blendMode` du matériau
que le template d'émetteur installe sur son renderer :

```
/Niagara/DefaultAssets/DefaultSpriteMaterial  ->  BLEND_Additive / MSM_Unlit
```

**Additif.** Sur une ville blanche en plein jour, `SPEC_VFX §7.1` est catégorique : un additif
« ne disparaît pas un peu, il disparaît complètement ». Les cinq systèmes auraient compilé sans une
erreur, seraient superbes dans le viewport Niagara — dont le fond est **sombre** — et absents en jeu.
C'est le pire piège possible : celui dont la vérification par défaut vous donne raison.

> **La leçon de méthode** : le viewport d'un éditeur d'asset n'est pas le jeu. Ce contrôle-là a
> coûté un appel d'outil ; il a évité de livrer cinq assets invisibles avec un rapport confiant.
> Consigné en `12_PIEGES §5.126`. **`NS_LaserBeam` est dans le même cas et je ne l'ai pas touché.**

## Le détour assumé — `M_VFX_Unlit`

`SPEC_VFX §7` spécifie ce master depuis la S1 et `§8` le planifiait en tout premier. Il n'existait
pas, ni aucun `MI_`, ni `SM_VFX_Shard_Tri`. Le construire n'est pas une extension de périmètre :
c'est la condition pour que la demande — cinq VFX **visibles** — soit satisfaite.

23 expressions, `BLEND_Translucent` / `MSM_Unlit` / `TwoSided`. La chaîne complète est dans
`07_TUNING §16`. Deux choix qui méritent d'être écrits :

- **Le contour sombre est dans le master, pas dans chaque système.** `SPEC_VFX §5.3` en donne la
  formule en une ligne ; implémentée une fois, elle rend §1.1 règle 2 **gratuite** pour tous les
  systèmes présents et futurs. La couleur saturée occupe l'intérieur, `OD_Navy_Ink` occupe la bande
  extérieure. C'est ce qui doit faire tenir un effet devant le ciel comme devant un mur blanc.
- **Le mode anneau coûte un paramètre, pas un switch statique.** `shape × SmoothStep(InnerRadius,
  InnerRadius + SoftEdge, d)` : à `InnerRadius = 0` le facteur vaut 1 partout, on a un disque ; au-dessus,
  un anneau. Deux expressions au lieu d'un `StaticSwitch` et de deux chaînes à maintenir.

Ce que le master **ne fait pas** (formes `Star`/`Streak`, `Flicker`, switch `bAdditive`) est listé
dans `SPEC_VFX §7`. Aucun n'était nécessaire ici ; les inventer « au cas où » aurait été du gold
plating sur une DA choisie pour produire vite.

## Les cinq systèmes

Un patron unique, décliné : un émetteur de **forme** (`SimpleSpriteBurst`) + un émetteur d'**éclats**
(`OmnidirectionalBurst`), et un troisième pour le **cœur sombre** du headshot que `§1.1` règle 3
exige explicitement. `MinimalLightweight` comme système de base, son émetteur hérité retiré.

| Asset | Émetteurs | Durée | Couleurs (tokens) |
|---|---|---|---|
| `NS_Muzzle` | Flash 25 uu + 4 éclats | 0.08 s | `OD_Magenta_Player` |
| `NS_LaserImpact` | Anneau 60 uu + 8 éclats | 0.25 s | `OD_Magenta_Player` |
| `NS_Headshot` | Cœur navy 60 uu (0.12 s) + anneau 140 uu + 16 éclats | 0.35 s | `OD_Navy_Ink` → `OD_Magenta_Player` |
| `NS_EnemyDeath` | Anneau ambre 200 uu (0.30 s) + 20 éclats navy qui **tombent** | 0.60 s | `OD_Amber_Enemy` + `OD_Navy_Deep` |
| `NS_Dash` | Anneau 200 uu + 10 éclats | 0.20 s | `OD_Magenta_Player` |

**Aucune de ces valeurs n'est de moi** : durées, couleurs, tailles et quantités viennent de
`SPEC_VFX §2`, reportées dans `07_TUNING §16`. Ce que la spec ne chiffrait pas — vitesse et taille
des éclats, drag, rayon d'émission — est marqué `[À CALIBRER]` et calé sur les intervalles de la
recette A de `§5.2`. Les couleurs sont des **User Parameters** : rien en dur nulle part.

**Deux fusions.** `Impact_Surface` + `Impact_Enemy` d'un côté, `Death_Shatter` + `Death_Ring` de
l'autre. Deux systèmes qui partent toujours ensemble au même point deviennent deux **émetteurs** :
un seul spawn, un seul asset à régler, une seule entrée dans le budget de `§6`. La table de
correspondance avec le catalogue est dans `SPEC_VFX §2`, parce que six assets qui ne portent pas le
nom que la spec annonce, c'est exactement le genre d'écart qui coûte une heure au prochain agent.

**Le fondu est encore gratuit** : `ScaleColor.Scale Alpha` des templates est déjà une courbe sur
l'âge. Comme au J14 pour le faisceau, je n'ai rien câblé pour l'obtenir.

## Le câblage — quatre graphes, aucune réécriture

`PlayFireFX`, `StartDash` et `Die` portent de la logique validée manche en main. Chirurgie
(`create_node` / `connect_pins`), jamais de DSL, et un `assert` sur le compte attendu à chaque fois.

| Graphe | Avant | Après | Ce qui est ajouté |
|---|---|---|---|
| `BP_LaserWeapon.ProcessHit` | 17 | **18** | copie de `bHeadshot` en tête |
| `BP_LaserWeapon.PlayFireFX` | 23 | **31** | muzzle + `Branch` headshot/impact |
| `BPC_Dash.StartDash` | 37 | **41** | burst de dash en fin de branche acceptée |
| `BP_EnemyBase.Die` | 34 | **36** | burst de mort après le son |

### Le seul vrai piège de conception de la session

`PlayFireFX` reçoit `(Hit, bBlockingHit)` — pas de booléen de headshot. La solution évidente est
d'appeler `IsHeadshot(Hit)` sur place. **Elle est fausse**, et `12_PIEGES §6.25` le dit depuis le J9 :

```
TryFire:  ResolveShot -> ApplyShotHeat -> ProcessHit(...) -> PlayFireFX(...)
```

`ProcessHit` **détruit l'acteur** quand le coup est létal. `IsHeadshot` lit
`HitComponent.ComponentHasTag("Head")` : sur un headshot mortel, le composant est `pending kill` et
la fonction renvoie **faux**. Le meilleur tir du jeu aurait joué le VFX d'impact ordinaire — et rien
n'aurait signalé l'erreur, puisque le VFX ordinaire est un chemin légitime.

Le correctif est celui que le piège prescrit : **classer avant d'infliger**. Un
`SetbLastShotWasHeadshot(bHeadshot)` en tête de `ProcessHit`, avant le cast et avant les dégâts, et
`PlayFireFX` lit le **booléen copié**. Ce n'est pas de la prudence, c'est la même erreur d'**ordre**
que le J9, repérée avant qu'elle ne coûte un playtest.

### Le `Scale` à `(1,1,1)`, encore

Trois nouveaux `SpawnSystemAtLocation`. Le défaut du pin `Scale` est `(0,0,0)` — système invisible,
zéro erreur. Posé explicitement sur les trois, **et relu** dans le dump de pins. Le J14 s'est fait
avoir dessus ; « connaître un piège ne le désamorce pas, seul le geste le désamorce ».

## Ce que la mesure a corrigé dans le registre lui-même — `§5.127`

`12_PIEGES §5.27` dit : écrire un défaut sur le CDO **et** sur le template d'instance. C'était
**incomplet**. Relevé avant toute écriture :

```
Dash_GEN_VARIABLE            DashFX      = None
ChildActor_Laser…_CAT        MuzzleFX / ImpactFX / HeadshotFX = None
BP_Enemy_Grunt   (CDO)       DeathFX     = None
BP_Enemy_Shooter (CDO)       DeathFX     = None
7 ennemis placés (niveau)    DeathFX     = None
```

Le cas des **sous-classes** est neuf. Hypothèse évidente : « je n'ai pas recompilé les enfants ».
**Sonde discriminante écrite avant le test** : recompiler Grunt et Shooter *seuls* et relire — si la
propagation existe, la valeur apparaît. Elle est restée à `None`. Ce n'est donc pas un défaut de
recompilation, c'est l'**ordre** : `add_variable` crée la variable à `None`, la compilation
réinstancie enfants et instances avec ce `None`, et l'écriture du défaut parent arrive trop tard.

Six porteurs écrits, six relus. Sans ce passage, `NS_Dash` et `NS_EnemyDeath` n'auraient **jamais**
été spawnés en jeu — et le symptôme aurait été « le dash n'a pas de VFX », qui envoie chercher dans
le graphe, c'est-à-dire au mauvais endroit.

## Ce que je remonte à Louis sans y toucher

1. **`NS_LaserBeam` est additif.** Son ruban tourne sur `DefaultRIbbonMaterial`, `BLEND_Additive` :
   exactement le problème de lisibilité que je viens de corriger pour les cinq autres. Hors périmètre
   explicite de la session. Correctif : un `M_VFX_Beam` translucide + une ligne de `SetRendererData`.
2. **La doc porte deux valeurs linéaires concurrentes pour `OD_Magenta_Player`.**
   `(0.910, 0.200, 0.431)` — le HEX divisé par 255 — vit dans `LaserDebug_LineColor`,
   `TargetDebug_HitSphereColor` et `NS_LaserBeam`. `(0.806952, 0.033105, 0.155926)` — la conversion
   sRGB→linéaire que `PALETTE.md §8` **impose** — vit dans `Hitmarker_KillColor`, `SPEC_UI_HUD` et,
   désormais, les cinq systèmes du J14b. J'ai suivi la palette, qui fait autorité sur les couleurs.
   **Conséquence visible : le muzzle sera plus saturé que le faisceau qu'il accompagne.** Deux
   sorties possibles — aligner le beam sur la valeur correcte (une valeur, deux endroits), ou
   inscrire l'écart dans `PALETTE.md`. **Je ne tranche pas : c'est un choix d'image.**
3. **Les anneaux ne s'agrandissent pas** (`SPEC_VFX §2` en demande un 200 → 400 pour la mort). Le
   template ne porte pas `Scale Sprite Size by Life` et l'ajouter suppose d'écrire une courbe dans
   un dynamic input. C'est le premier écart à combler si les effets paraissent mous.

## Checklist de test manuel (R8) — dans `L_Sandbox_Movement`

Le seul juge, c'est la manche en main. Ce qu'il faut regarder, dans l'ordre :

1. **Tirer face à un mur blanc en plein soleil.** Vois-tu le flash au canon ? l'anneau d'impact ?
   → Si un effet manque totalement : c'est un `None` qui a survécu, pas un problème de réglage.
2. **Refaire face au ciel, puis face à un mur blanc à l'ombre** (`SPEC_VFX §9`, point 7).
   → Si ça disparaît sur l'un des trois fonds, **on épaissit `OutlineWidth` sur le `MI_`**, on ne
   monte **pas** `Intensity` — la monter rapproche du fond et supprime l'effet.
3. **Headshot un Grunt.** L'effet doit être **surclassant** : plus large, cœur sombre visible, et
   nettement différent d'un tir au corps. Fais-en un **létal** et un **non létal**.
   → Si le létal joue le petit anneau au lieu du gros, la copie de `bHeadshot` n'a pas pris : dis-le,
   c'est mesurable en une sonde.
4. **Tuer un Grunt.** Anneau **orange** + éclats **sombres qui tombent**. L'orange doit dire
   « ennemi », pas se confondre avec ton magenta.
5. **Dash en pleine course, puis dash à l'arrêt.** L'anneau reste-t-il là où tu es parti ?
   Est-ce lisible à 4000 uu/s ou est-ce que ça passe trop vite pour exister ?
6. **Enchaîner tir → headshot → kill → dash en 3 secondes.** Question qui compte :
   **est-ce que tu lis encore ce qui se passe, ou est-ce que l'écran est devenu une soupe ?**
   Si c'est la soupe, la première variable à baisser est `ShardCount`, pas la taille.
7. **Regarder la chaleur et le son** : rien de ce qui existait ne doit avoir bougé — les deux sons
   de tir, le son d'impact, le faisceau, le son de dash, le ragdoll et le dissolve à la mort.

## Vérifications de fin de session

- [x] 5 systèmes : `GetSystemCompileState` **et** `GetStackIssues` → **0 erreur, 0 warning** chacun
- [x] **Chaque input écrit a été relu** (durées, tailles, vitesses, gravité, drag, liens `User.*`)
- [x] `M_VFX_Unlit` recompilé sans erreur ; `MP_EmissiveColor` et `MP_Opacity` relus connectés
- [x] Dépendances relevées : les 5 systèmes pointent bien sur `M_VFX_Unlit` / `MI_VFX_Ring` / `MI_VFX_Shard`
- [x] 6 Blueprints recompilés en **`warnings_as_errors`**, zéro warning
- [x] Nœuds recomptés avec `assert` : 17→18, 23→31, 37→41, 34→36 ; graphes relus après écriture
- [x] `Scale = (1,1,1)` relu sur les 4 `SpawnSystemAtLocation` du projet
- [x] Défauts relus sur les 6 porteurs (CDO, `_CAT`, `_GEN_VARIABLE`, sous-classes, instances)
- [x] Assets sauvegardés, `is_dirty` faux partout, tailles disque relevées (aucun asset n'a maigri)
- [x] `git status` : **seuls** les fichiers attendus sont modifiés, aucun collatéral
- [ ] **3 minutes de jeu réel — PAS FAITES.** Rien n'a tourné en PIE
- [ ] Commit — **en attente du playtest de Louis (R10)**
