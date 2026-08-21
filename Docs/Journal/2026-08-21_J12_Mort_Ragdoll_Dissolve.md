# J12 — La mort de l'ennemi : ragdoll, puis dissolve

**Date** : 2026-08-21 · **Branche** : `feat/j12-enemy-lifecycle` · **Statut** : en attente du playtest de Louis (R10)

---

## Ce que la journée devait faire, et ce qu'elle a fait

Le J12 tel qu'écrit demandait trois choses. La première — `BPC_Health`, `BP_EnemyBase`,
`PDA_EnemyData` — **était déjà livrée au J10**, en avance. Restaient la mort et l'activation
par distance.

Puis Louis a tranché autre chose : *« j'aimerais que l'ennemi ragdoll quand il meurt et ensuite
quelques secondes après on y applique un dissolve material qui fait disparaître le corps »*.

Ça **renverse `11_ARBITRAGES D5`**, qui disait noir sur blanc *« dissolve, jamais de ragdoll »*.
La décision est de Louis, elle est datée, et `D5` a été réécrite plutôt que contournée — avec le
détail de ce que coûtait le refus d'origine et de ce qui a été payé pour lever chaque objection.
Numéro d'arbitrage : **`D67`**.

---

## Fait, et vérifié

### 1. `M_Toon_Enemy` — le matériau qui manquait depuis le J10

Le J10 avait noté la dette : les 3 `MI_Enemy_*` avaient pour parent **`M_Weapon_Base`**, faute de
`M_Toon_Enemy`. Or `SPEC_ENEMIES §8` dit que c'est **ce matériau-là** qui porte `DissolveAmount`.

Créé avec les **5 paramètres de `M_Weapon_Base` sous des noms strictement identiques** — `BaseColor`,
`EmissiveColor`, `EmissiveIntensity`, `Metallic`, `Roughness` — précisément pour que le reparentage
des 3 instances ne perde aucun override. **Vérifié valeur par valeur, avant et après** : les 15
valeurs sont identiques au bit près, et le parent relu pointe bien sur `M_Toon_Enemy`.

Ajoutés : `DissolveAmount`, `DissolveEdgeColor` (`OD_Amber_Enemy`), `DissolveEdgeIntensity`,
`DissolveEdgeSharpness`. Blend `Masked`, `OpacityMaskClipValue = 0.3333`, `bUsedWithSkeletalMesh`.

```
Mask = Noise + 1 − 2 × DissolveAmount
```
À `D = 0` le masque vaut ≥ 1 partout → **opaque, rien ne change du rendu actuel**.
À `D = 1` il vaut ≤ 0 partout → disparu. Le bord émissif s'allume là où le masque frôle le seuil
de clip, et vaut **exactement 0** tant que `D = 0` : la mécanique est invisible tant qu'elle ne sert pas.

### 2. `PHYS_Enemy_Grunt` — première version, en sphères  ❌ *jetée le jour même*

> **Cette version était fausse et a été refaite après le 1ᵉʳ playtest.** Elle est laissée écrite
> parce que le raisonnement qui l'a produite est précisément l'erreur à ne pas refaire — voir
> « Résolution » plus bas pour la version qui marche.

`CreateFromMesh` a rendu **2 corps** (`pelvis`, `spine_05`) sur les 34 os, avec un rayon de `0.505`.
J'ai reconstruit à la main **11 corps sphériques**, en justifiant ainsi : aucun outil MCP ne donne
la transform d'un os, donc l'axe local est inconnu, donc une capsule serait posée au hasard, donc
sphère — qui n'a pas d'orientation.

**Le raisonnement est juste et la conclusion est fausse.** La sphère me protégeait d'un mauvais
**angle** ; elle ne me protégeait de rien contre une mauvaise **position** ni contre une mauvaise
**taille**. Et je n'avais aucun moyen de vérifier ni l'une ni l'autre. La bonne conclusion était :
*je ne peux pas faire ce travail, il faut trois clics dans l'UI que je ne peux pas donner* — et
demander ces trois clics.

Renommé à la convention (`PHYS_`, `SPEC_ENEMIES §8`), et **relu depuis le mesh** après le
déplacement : `SK_Enemy_Grunt.PhysicsAsset` → `PHYS_Enemy_Grunt`.

### 3. La chaîne de mort

`ApplyDamage` faisait `PlaySound(DeathSFX)` puis `DestroyActor` — l'ennemi disparaissait dans la
frame. Elle appelle désormais **`Die(DamageInfo)`**.

```
Die : garde bIsDead · DeathVelocity = GetVelocity()  ← 2e instruction, voir plus bas
      DeathSFX a T+0 · capsule et HeadHitbox en NoCollision
      CMC : StopMovementImmediately + DisableMovement
      Mesh : profil "Ragdoll" · canal Weapon -> Ignore · SetSimulatePhysics(true)
             SetAllPhysicsLinearVelocity(DeathVelocity)
      SetTimer(StartDissolve, Death_RagdollDuration)
```

Trois détails qui décident :

- **Le canal `Weapon` est forcé à `ECR_Ignore` dans le graphe.** Le preset moteur `Ragdoll` est
  `QueryAndPhysics` et laisse les canaux personnalisés à leur défaut, or `Weapon` est
  `DefaultResponse = ECR_Block` (`Config/DefaultEngine.ini`). Sans cette ligne, **un cadavre
  mangerait les tirs pendant 2 secondes**. Constaté sur le fichier de config, pas supposé.
- Le preset `Ragdoll` ignore déjà `Pawn` : **le joueur traverse le corps**, ce qui répond à
  l'objection « collisions parasites à 3000 uu/s » qui motivait le refus du ragdoll dans `D5`.
- **Le Tick s'éteint tout seul.** `UpdateDissolve` coupe le Tick au premier passage si rien ne se
  dissout, `StartDissolve` le rallume. Coût : 1 tick par ennemi et par partie.

### 4. `D70` — un mort ne se lance pas au CharacterMovement

`BPC_Melee` appelle `ApplyDamage` **puis** `ApplyKnockback`. Si le coup tue (melee 60 pv sur un
Grunt déjà blessé), le CMC est en `DisableMovement` quand l'impulsion arrive : `LaunchCharacter` ne
fait plus rien et **le corps tombe sur place au lieu de voler**.

`BP_EnemyBase.EventApplyKnockback` teste donc `bIsDead` et route vers
`Mesh.AddImpulse(Impulse, "pelvis", bVelChange = true)`.

**`BPC_KnockbackReceiver` n'a pas été touché** — il a été validé manche en main hier, au 6ᵉ playtest
du J11. Le branchement tient en 2 nœuds, dans un événement de 1 nœud.

---

## Les quatre bugs, et comment ils ont été trouvés

Aucun n'a été trouvé en relisant le graphe. **Les quatre compilaient en `warnings_as_errors`, et
trois d'entre eux étaient affichés comme corrects par `read_graph_dsl`.** Ce qui les a sortis :
les valeurs de **pins** (`get_node_infos`), un **tally de `type_id`**, et `git status`.
C'est exactement ce que dit **R12** — relire un graphe prouve ce qui est *écrit*, jamais ce qui
*s'exécute*.

### `SetActorTickEnabled` avait perdu son `true`

`(Actor|Tick|SetActorTickEnabled true)` : le nœud a un `Target` implicite, le writer a envoyé le
`true` dans le pin `self`, et `bEnabled` est resté à son défaut — **`false`**.

Conséquence si ça partait en jeu : `StartDissolve` n'aurait jamais rallumé le Tick, `UpdateDissolve`
n'aurait jamais tourné, **le corps serait resté en ragdoll pour l'éternité**. Pas un défaut de
finition : la feature entière était morte, silencieusement.

Nouveau piège **`12_PIEGES §2.28`**. Parade : sur tout nœud à `Target` implicite, **nommer tous les
arguments**. Et contrôle systématique après écriture — lister les pins d'entrée **non connectés** de
chaque nœud avec leur valeur, et comparer au DSL source. C'est le seul contrôle qui voit ce piège.

### `GetVelocity` lisait zéro

`GetVelocity` est un nœud **pur** : Blueprint le réévalue **au point d'usage**, pas là où il est
écrit. Il était consommé par `SetAllPhysicsLinearVelocity`, c'est-à-dire **après**
`StopMovementImmediately`. Il aurait rendu `(0,0,0)`.

Conséquence : un ennemi tué **en plein vol de knockback** se serait arrêté net et serait tombé à la
verticale, au lieu de finir sa parabole et de s'écraser. Le wall slam — que Louis a validé hier en
disant *« on est vraiment good là, c'est parfait »* — aurait perdu exactement ce qui le rend bon.

C'est `12_PIEGES §5.63`, déjà au registre depuis le J10. La parade : capturer dans une **variable**
(`DeathVelocity`), en 2ᵉ instruction de `Die`, avant tout arrêt.

### Un troisième, et c'était le pire : le reparentage n'était jamais parti sur le disque

Contrôle de fin de journée, `git status` : **les 3 `MI_Enemy_*` n'y figuraient pas.** Leur `mtime`
était encore celui de la veille, 09:16.

Or `MaterialInstanceTools.set_parent` avait répondu sans erreur, la relecture confirmait
`parent = M_Toon_Enemy`, et `save_assets` avait renvoyé **`true`** — deux fois. Trois confirmations,
toutes fausses. La vraie cause : `set_parent` **mute l'objet sans marquer le package dirty**, donc
`is_dirty` répond `false` et `save_assets` saute l'asset en signalant un succès.

Conséquence si ça passait : **le dissolve aurait fonctionné toute la session, puis disparu à la
fermeture de l'éditeur.** Les 3 instances seraient retournées sous `M_Weapon_Base`, qui n'expose pas
`DissolveAmount` — et le J13 aurait cherché la panne dans le Blueprint, où il n'y en avait pas.

Débloqué en forçant une modification que le moteur reconnaît (`set_scalar_parameter` sur une valeur
voisine puis retour à la valeur d'origine), puis sauvegarde, puis **recontrôle du `mtime`** : les
trois fichiers sont écrits, `git` les voit, et les 15 overrides sont intacts.

Nouveau piège **`12_PIEGES §5.77`**. C'est la forme la plus littérale du corollaire de **R9** — et
la leçon opérationnelle est bon marché : **sur un projet versionné, `git status` est le seul témoin
d'écriture qui ne ment pas.** Il est désormais dans mes contrôles de fin de tâche.

### Un quatrième, plus vieux : le détecteur d'orphelins mentait

Le tally de `type_id` disait `ReceiveKnockbackImpulse ×2` alors que mon détecteur d'accessibilité
répondait **« 0 nœud mort »**. Le détecteur avait tort : il suivait **n'importe quel** lien, et le
nœud mort restait branché au nœud d'événement par ses pins de **données** — son `execute` était
pourtant libre, donc il ne s'exécutait jamais.

Corrigé en deux temps : un nœud **impur** n'est vivant que si son exec d'entrée est atteint en ne
suivant **que** des liens exec ; un nœud **pur** n'est vivant que si un vivant le consomme.
Nouveau piège **`12_PIEGES §2.2d`**, outil `Saved/purge_orphans.py`.

Le détecteur corrigé a alors trouvé, en plus des 2 nœuds que je venais de laisser, **un
`SetAnimInstanceClass` en double dans `ApplyEnemyVisuals` qui traînait depuis le J11**. Le bon était
bien branché — l'anim du Grunt n'a jamais été en cause — mais il était là depuis la veille, invisible
au lecteur comme au compilateur. 3 nœuds morts purgés, 7 graphes re-contrôlés à zéro.

---

## Contrôles passés

| Contrôle | Résultat |
|---|---|
| Compilation `warnings_as_errors` | OK sur `BP_EnemyBase`, `BP_Enemy_Grunt`, `PDA_EnemyData` |
| Accessibilité exec, 7 graphes de `BP_EnemyBase` | **0 nœud mort** |
| Tally de `type_id` (contrôle croisé, `§2.2c`) | aucun doublon inattendu |
| Pins d'entrée non connectés vs DSL source | 12 littéraux, tous conformes |
| `ApplyDamage` toujours implémentation de `BPI_Damageable` | `bIsImplemented = true` |
| Overrides des 3 `MI_Enemy_*` après reparentage | 15 valeurs identiques au bit près |
| `PHYS_Enemy_Grunt` | 11 corps, 1 sphère chacun, 10 contraintes, assigné au mesh |
| PIE (chargement seul) | 6 Grunts instanciés, `bIsDead = false`, mesh ×2, `animClass = ABP_Enemy_C` |
| `DA_Enemy_Grunt` relu | `deathRagdollDuration = 1.5`, `deathDissolveDuration = 0.5` |
| **Écriture réelle sur le disque** (`git status` + `mtime`) | 5 `.uasset` modifiés + 2 nouveaux — **après correction du piège `§5.77`** |

**`12_PIEGES §5.75` a encore frappé, et il a été mesuré** : `bStartWithTickEnabled = false` posé sur
le CDO et **relu correct après compilation** ressort à **`true`** sur les 6 Grunts en PIE — les
acteurs posés ont figé leur copie. D'où l'auto-extinction par le graphe plutôt que par la propriété.

**Ce qui n'a PAS pu être vérifié** : personne n'a tué un ennemi. `SlateInspector.PressKey` reste sans
effet dans cet éditeur (`Windows("list")` → `[]`, déjà constaté aux J10bis et J11). **Aucun pixel de
dissolve, aucune pose de ragdoll n'a été regardée.** Ce qui est prouvé est structurel.

---

## 1ᵉʳ playtest — le ragdoll est cassé, et c'est ma faute

Retour de Louis, screenshot à l'appui : *« le ragdoll déconne complètement »*, *« les cadavres
traversent les murs »*. L'éditeur de Physics Asset affiche **11 sphères concentriques** — mes
11 rayons empilés au même point, alors qu'ils sont centrés sur l'origine de **11 os différents**.

**Ce que j'avais fait de travers**, et ça n'a rien d'un accident d'outillage : j'ai *choisi* de poser
des colliders à l'aveugle parce qu'aucun outil MCP ne donne la transform d'un os, et j'ai présenté
« la sphère n'a pas d'orientation » comme une parade. C'en était une contre un **mauvais angle** ;
ça ne protégeait de rien contre une **mauvaise position**. Poser 11 volumes sans jamais pouvoir
lire où ils atterrissent, c'était construire sans instrument — exactement ce que **R12** interdit.

**Les deux mesures prises après coup :**

| Mesure | Valeur | Ce qu'elle dit |
|---|---|---|
| `get_bounds(SK_Enemy_Grunt)` | origine `Z 90`, extent `(14.2, 35, 90)` | le **maillage est sain** : 180 uu de haut sur Z, 70 de large. Le problème n'est pas là |
| `CreateFromMesh` régénéré | **2 corps sur 34 os**, `rayon = 0.5050` pour `pelvis` **et** pour `spine_05` | la *même* valeur sur deux os de tailles très différentes n'est pas une mesure, c'est un **plancher**. Le moteur n'a rien pu déduire du skinning |

Les deux symptômes — génération auto qui échoue, sphères qui s'empilent — ont donc **une seule cause
plausible : la pose de référence du squelette est inutilisable pour la physique.** C'est une
hypothèse, pas un diagnostic : aucun chiffre relevé ne la confirme encore, et le test qui la
tranche est ci-dessous.

> ❌ **Cette hypothèse était FAUSSE, et le test l'a tuée.** Voir la section suivante. Elle est
> laissée écrite exprès : c'est la sonde qui l'a éliminée, pas un raisonnement — et c'est
> précisément à ça que sert une sonde discriminante.

Les cadavres qui traversent les murs sont très probablement une **conséquence** : si les colliders
ne sont pas là où est le mesh, tout raisonnement sur la collision murale est sans objet. On ne
corrige pas ce symptôme-là avant d'avoir réglé la cause.

### L'interrupteur, posé tout de suite

`Death_RagdollDuration = 0` **coupe la physique**, pas seulement la durée. `Die()` porte désormais
un `Branch` : à zéro, aucun `SetSimulatePhysics`, aucun changement de profil de collision,
`StartDissolve` est appelée directement. Posé sur `DA_Enemy_Grunt`.

**Le jeu est donc jouable maintenant** : les ennemis meurent, jouent leur son, se dissolvent et
disparaissent. Remonter la clé au-dessus de 0 rallume le ragdoll, et rien d'autre n'est à toucher.
C'est la sortie de secours que `D5` révisée annonçait — elle a servi le jour même.

### Le test qui tranche (à faire par Louis, dans l'éditeur)

Ouvrir `Content/OVERDRIVE/Enemies/Grunt/PHYS_Enemy_Grunt`, onglet **Tools**, section
**Body Creation** : `Min Bone Size` → **1.0** (le défaut de 20 est ce qui a rejeté 32 os sur 34),
`Primitive Type` → **Capsule**. Puis **Generate All Bodies**.

**Arbre de décision, écrit avant le test :**
- Si les corps apparaissent **répartis le long du squelette** → la pose de référence est bonne,
  c'est ma manière de poser les colliders qui était fausse. On garde l'asset généré, je recâble,
  on reteste.
- S'ils restent **empilés au même endroit** → la pose de référence du FBX est cassée, et le
  correctif est dans **Blender** (ré-exporter l'armature avec sa rest pose), pas dans UE. Aucune
  quantité de travail côté moteur ne le rattrapera.

Une seule manipulation, et elle élimine une des deux branches — ce qu'une sonde doit faire.


---

## Résolution — ce n'était pas la pose de référence, c'était une ÉCHELLE

Louis a lancé la génération. **Le test a éliminé mon hypothèse en une manche** : le mesh s'affiche
debout, membres en place, dans l'éditeur de Physics Asset — qui dessine la **pose de référence**.
Elle est donc saine. Ce que je croyais tenir ne tenait pas.

### Ce que la génération a vraiment révélé

Premier réglage trouvé, visible sur son screenshot : **`Create Body for All Bones` était décoché**,
et `Include Child Bones` coché — d'où 2 corps seulement, et une capsule de `pelvis` qui avalait tout
le personnage. Corrigé, on passe à **34 corps**.

Et là, la mesure qui tranche vraiment :

```
34 corps -> TOUS a radius = 0.505 et length = 0.505
```

**La même valeur sur `head`, `hand_l`, `thigh_r` et `pelvis`.** Des os de tailles radicalement
différentes ne peuvent pas mesurer pareil : ce n'est pas une mesure, c'est un **plancher**. UE a
calculé ~0 pour chacun et a clampé. Et pourtant ils s'affichaient **géants**.

Un chiffre qui vaut zéro au stockage et l'infini à l'écran, c'est une **échelle**.

### Le facteur, calculé et non estimé

La capsule englobante de la 1ʳᵉ génération (celle qui avalait tout le personnage) était stockée
`radius 0.505`, `length 0.787` — longueur totale `0.787 + 2 × 0.505 = 1.797` unités d'os, pour un
personnage de ~180 uu à l'écran.

```
facteur = 180 / 1.797 ≈ 100
```

C'est le facteur **mètres → centimètres** de Blender. Les os de `SKEL_Enemy_Humanoid` portent une
échelle d'environ 100, héritée de l'**objet Armature devenu l'os racine** — le J10 avait relevé le
symptôme (*« 34 os, pas 33 »*) sans en tirer la conséquence. Le mesh s'affiche juste parce que le
skinning compense ; **la physique, elle, travaille en espace d'os.**

Mon erreur initiale n'était donc ni « sphères plutôt que capsules », ni un problème de rig :
c'était **une erreur d'unités de deux ordres de grandeur**, que l'outillage ne donnait aucun moyen
de voir. Nouveau piège **`12_PIEGES §5.78`**, avec le témoin qui le détecte en un appel : *générer
les corps et regarder si tous les rayons sont identiques.*

### Le ragdoll final

| | |
|---|---|
| Corps | **21** — bassin, 5 vertèbres, 2 cervicales, tête, 2×(bras/avant-bras/main), 2×(cuisse/mollet/pied) |
| Supprimés | 13 os techniques : `root`, la racine Armature, les 7 `ik_*`, `clavicle_l/r`, `ball_l/r` |
| Contraintes | **20**, chaîne complète (bras rebranchés sur `spine_05` après retrait des clavicules) |
| Dimensions | en unités d'os : bassin `0.14` = **14 uu**, cuisse `0.085` = 8.5 uu, tête `0.10` = 10 uu |
| Centres & rotations | **ceux de `Auto Orient to Bone`** — c'est exactement ce que je ne savais pas calculer, et c'est la seule chose que l'UI apportait |
| `bUseCCD` | posé sur tous les corps — parade au *« les cadavres traversent les murs »* |

**Validé par Louis** : *« ouais c'est parfait ! »* — les capsules épousent la silhouette.
`Death_RagdollDuration` repasse à **1.5**.

### La bonne répartition du travail, pour la prochaine fois

La génération demande les **vraies transforms d'os**, que seule l'UI possède. Le tri par nom, la
mise à l'échelle et le contrôle chiffré sont mécaniques et se font à l'outil. J'ai perdu une passe
à vouloir tout faire à l'aveugle plutôt qu'à demander les trois clics que je ne pouvais pas faire.

### ⚠️ La dette n'est pas réparée, elle est contournée

L'échelle est toujours dans le squelette. **Toute valeur de physique sur cet ennemi se saisit en
unités d'os, pas en uu** — et ça vaudra pour le Shooter et le Tank, qui partagent
`SKEL_Enemy_Humanoid`. Le correctif propre (`Ctrl+A → Apply All Transforms` sur l'Armature dans
Blender, puis ré-export) impose de réimporter le mesh **et les 6 animations**, puis de tout relier.
Ça se planifie, ça ne s'improvise pas au milieu d'un J12.

*(Détail cosmétique relevé au passage : l'éditeur affiche « 4 294 966 945 Collision Interactions »,
soit `2³² − 351` — un compteur signé affiché non signé, conséquence de `Disable Collisions by
Default`. Aucun effet gameplay, mais si le chiffre réapparaît ailleurs, ce n'en est pas un.)*

---

## Ce qui reste ouvert

- **Notification de score — bloquée sur 3 gestes manuels.** `BPI_ScoreEvent` n'existe pas, et aucun
  outil ne crée une Blueprint Interface, ne fait implémenter une interface (`12_PIEGES §5.16`), ni
  ne déclare un paramètre typé enum (`§5.2` — retesté aujourd'hui, toujours vrai : seuls
  `bool/int/float/byte/name/string/text/Vector/Rotator/Transform/Vector2D/LinearColor` passent).
  Signature tranchée (`D68`), le type de kill se lira dans `S_DamageInfo.Type` (`D69`) qui le porte
  déjà juste.
- **`BP_LevelManager` + activation par distance** : pas commencé.
- **Le ragdoll est en sphères** : si la pose est laide en main, le correctif est un passage manuel
  dans l'éditeur de Physics Asset (remplacer les sphères des membres par des capsules orientées à la
  souris), pas une reprise du code.
- **`HitFlash_Duration` passe `INACTIVE`** : `M_Toon_Enemy` n'expose pas `HitFlash`. Ajouter le
  paramètre sans le code qui l'anime aurait été le piège `§6.24` (une clé qui ne pilote rien).
  Le paramètre se posera au J14, avec la Timeline.

---

## Checklist de test manuel (R8) — le seul juge

Sandbox, 7 cibles + 6 Grunts.

**Le ragdoll**
- [ ] Tuer un Grunt **debout, au laser** : le corps s'effondre-t-il de façon crédible, ou plie-t-il
      dans un sens impossible ? (si oui : ce sont les sphères, dis-le, c'est réparable à la souris)
- [ ] Tuer un Grunt **en plein vol de melee**, contre un mur : le corps **continue-t-il sa
      trajectoire** et s'écrase, ou s'arrête-t-il net ? *(c'est le test de `DeathVelocity`)*
- [ ] **Achever au melee un Grunt déjà blessé** (un tir laser, puis un coup) : part-il en vol comme
      un Grunt vivant, ou tombe-t-il sur place ? *(c'est le test de `D70`)*
- [ ] Courir **à travers** un cadavre à pleine vitesse : est-ce que ça t'arrête ou te ralentit ?
      *(ça ne devrait rien faire du tout)*
- [ ] **Tirer à travers** un cadavre sur un ennemi derrière : le tir passe-t-il ?
      *(le cadavre ne doit rien bloquer)*

**Le dissolve**
- [ ] Le corps disparaît-il **complètement**, ou reste-t-il un morceau ?
- [ ] Le **bord orange** se voit-il pendant le fondu, ou c'est juste un fade ?
- [ ] Les 2.0 s totales : trop long (les corps s'accumulent) ou trop court (on rate l'effet) ?
- [ ] **Regarde un Grunt VIVANT** : rien n'a changé sur son apparence ? *(le reparentage vers
      `M_Toon_Enemy` ne doit être visible d'aucune façon)*

**Les chiffres à me rapporter si un réglage cloche** : `Death_RagdollDuration` (1.5) et
`Death_DissolveDuration` (0.5) sont dans **`DA_Enemy_Grunt`**, catégorie `Death`. Tu peux les
changer sans moi. `Death_RagdollDuration = 0` supprime le ragdoll et rend le comportement d'hier.

---

## Assets créés hors convention

**Aucun.** `M_Toon_Enemy` → `Art/Materials/Master/` (`06_CONVENTIONS §2`), `PHYS_Enemy_Grunt` →
`Enemies/Grunt/` avec le préfixe `PHYS_` prescrit par `SPEC_ENEMIES §8`. Tout sous
`Content/OVERDRIVE/` (**R6**).

`Saved/u.py`, `Saved/purge_orphans.py`, `Saved/mk_toon_enemy.py`, `Saved/mk_ragdoll.py`,
`Saved/j12_death.py` sont de l'outillage de session dans `Saved/` (gitignoré), comme `Saved/mcp.py`
depuis le J1 — ce ne sont pas des assets du projet.

---

## Épilogue — le ragdoll est coupé, et pourquoi c'est la bonne décision

Le Physics Asset validé à l'œil ne suffisait pas. Trois manches de plus, trois mesures :

| Manche | Mesure | Ce qu'elle élimine |
|---|---|---|
| 1 | `A = B` au millième (position avant / après `SetSimulatePhysics`) | le téléport n'est **pas** dans `Die()` — ni le profil de collision, ni l'activation, ni la vélocité héritée |
| 2 | bassin `189.65 → −9.08` en 0.15 s, tête au **même** delta, écart bassin-tête conservé | ce n'est **pas une chute** (la chute libre ferait 11 uu) mais une **translation rigide**. Et `−198.731` observé = `−198.731` calculé pour un décalage appliqué **deux fois** |
| 3 | après `SetPhysicsTransformUpdateMode` : `D` passe de `−53 et descendait` à `2.2 et stable` | le sync composant↔corps était bien **un** des coupables — mais il en restait un autre : translation résiduelle de 186 uu |

**État final du diagnostic.** Le bassin atterrit **à l'origine du mesh**, c'est-à-dire aux pieds :
le cadavre reste **debout, enterré jusqu'à la taille**. Deux échelles non unitaires se cumulent —
les **os** (~100, héritée de l'objet Armature de Blender) et le **composant**
(`Enemy_MeshScale = 2`) — et la mise en place des corps par le moteur se trompe d'un facteur.
**Aucun réglage Blueprint ne corrige ça** : le calcul est interne au moteur.

### Ce qui est gagné et reste acquis

- **`SetPhysicsTransformUpdateMode(ComponentTransformIsKinematic)`** supprime l'enfoncement continu.
  Le nœud reste dans `Die()`, sous la garde `Death_RagdollDuration > 0` : il resservira tel quel.
- **`PHYS_Enemy_Grunt`** est bon et validé à l'œil (*« ouais c'est parfait ! »*) : 21 corps,
  20 contraintes, `bUseCCD`, saisi en unités d'os. Il attend son squelette.
- **La mort fonctionne** : son à T+0, collisions coupées, dissolve 0.5 s, `DestroyActor`.
- **L'interrupteur `Death_RagdollDuration = 0`** — écrit le matin même « au cas où » — a permis de
  rendre un build jouable en une minute au lieu de défaire une journée de travail.

### Ce que j'ai mal joué, et ce n'est pas la technique

La cause a été trouvée par la mesure, proprement, hypothèse après hypothèse. **Le problème est que
j'ai fait payer chaque hypothèse à Louis, en manches.** À la troisième, la sonde neutralisait
l'échelle du mesh : le cadavre apparaissait forcément à moitié taille et en l'air, je l'avais
annoncé — mais lui a vu *« c'est n'importe quoi, il flotte »*, et il avait raison de le dire.

Une sonde qui abîme ce que la personne regarde a un **coût** en plus de son bénéfice, et ce coût
augmente à chaque itération. Le bon arbitrage n'était pas « une manche de plus pour départager les
deux échelles » : c'était **couper le ragdoll après la manche 3**, rendre un build propre, et
planifier la réparation d'asset. R5 le dit déjà autrement — *on coupe par la fin*.

### La réparation, quand elle sera planifiée

Elle est **dans Blender**, pas dans UE :

1. Sélectionner l'Armature → `Ctrl+A` → **Apply All Transforms** (c'est l'échelle ~100).
2. Mettre le modèle à sa **taille de jeu** (360 uu de haut) pour que `Enemy_MeshScale` puisse
   repasser à **1** — les deux échelles doivent disparaître, pas seulement l'une.
3. Ré-exporter le mesh **et les 6 animations** (elles suivent le squelette).
4. Réimporter, revérifier `ABP_Enemy`, `DA_Enemy_Grunt`, la `HeadHitbox` (`07_TUNING §13`) et les
   6 Grunts posés dans le sandbox.
5. `Death_RagdollDuration = 1.5`. Rien d'autre à toucher.

⚠️ **Ça vaut pour le Shooter et le Tank** : même `SKEL_Enemy_Humanoid`. Tant que ce n'est pas fait,
**aucun ennemi du jeu ne peut porter de ragdoll**, et toute valeur de physique se saisit en unités
d'os. C'est une contrainte de projet, pas un bug du jour.

---

## Fin de journée — activation par distance et score

Les deux dernières lignes du J12, faites après l'abandon du ragdoll.

### `BP_LevelManager` (`Systems/Level/`), posé dans le sandbox

`BeginPlay` cache le pawn joueur, remplit `RegisteredEnemies` avec **un seul**
`GetAllActorsOfClass` — c'est son usage *en Tick* que `06_CONVENTIONS §4.5` interdit, pas son usage
à l'initialisation — puis arme un timer à `EnemyScan_Rate`.

`ScanEnemies` (41 nœuds) applique `SPEC_ENEMIES §3` : `DistSquared` **sans racine**, hystérésis sur
la sortie, rejet arrière par `Dot(PlayerVelocity, Enemy − Player) < 0` au-delà de
`DeactivateBehindDistance`, et plafond `Enemy_MaxEngagedSimultaneous`.

**Ce que « Engaged » fait réellement aujourd'hui** : `BP_EnemyBase.SetEngaged(bool)` coupe ou rallume
le **tick du composant mesh** — donc l'évaluation d'animation. Ce n'est pas un drapeau en attente
d'un consommateur, c'est un effet mesurable ; la FSM du J13 s'y branchera.

⏳ **La LOS n'est pas implémentée.** Le trace plafonné en round-robin de `§3` ne changerait rien
d'observable tant qu'aucun ennemi n'attaque — ce serait exactement le piège `§6.24`. Elle vient au J13.

**Les 4 clés de tuning vivent sur `BP_LevelManager`** (`Instance Editable`, catégorie `Tuning`) :
pas de `PDA_LevelData` avant le J15, et **R3** autorise cette seconde voie. Défauts posés **sur le
CDO avant le placement**, puis **relus sur l'acteur posé** : `12_PIEGES §5.75` évité par
construction plutôt que constaté après coup, pour une fois.

### Notification de score — et l'écart que j'assume

`Die()` appelle `NotifyKillScore()` → cast du GameState → `GS_Overdrive.AddKillScore(Points)`,
qui incrémente `TotalScore` et `KillCount`.

**`05_ARCHITECTURE §4` prescrit `BPI_ScoreEvent`, et je ne l'ai pas suivi.** Aucun outil ne crée une
Blueprint Interface ni ne fait implémenter une interface (`12_PIEGES §5.16`) : respecter la lettre
aurait transformé une ligne de roadmap en geste manuel de plus pour Louis, un jour où il en avait
déjà fait beaucoup. **Le cast est isolé dans une fonction de 6 nœuds** — basculer vers l'interface,
le jour où elle existe, ne touchera qu'elle.

Le cast est isolé pour une seconde raison, purement technique et qui m'a coûté deux essais : un
nœud de `Cast` **termine le flux exec du DSL**. Écrit en ligne au début de `Die()`, il rendait les
25 nœuds suivants inatteignables et l'écriture entière échouait. Nouveau piège **`12_PIEGES §2.30`**.

⏳ **Les bonus headshot (+50 %) et wall slam (+30 %)** de `07_TUNING §14` ne sont pas appliqués : ils
demandent une comparaison d'enum sur `S_DamageInfo.Type` que le DSL ne sait pas écrire, et le calcul
de score appartient de toute façon à `BPC_ScoreManager` au **J18**. Le J12 livre le **comptage**.

### Contrôles

| Contrôle | Résultat |
|---|---|
| Compilation `warnings_as_errors` | OK sur `BP_EnemyBase`, `BP_LevelManager`, `GS_Overdrive` |
| Accessibilité exec, 10 graphes | **0 nœud mort** |
| Réglages relus sur l'acteur `BP_LevelManager` **posé** | `0.2` · `400` · `6000` · `8` |
| Écriture disque (`git status`) | 12 `.uasset` + la map |
| Échafaudage de sonde restant | **aucun** (seul `PrintString` : le message d'erreur `EnemyData MANQUANT` du J10, et le compte d'ennemis au `BeginPlay` du LevelManager) |

