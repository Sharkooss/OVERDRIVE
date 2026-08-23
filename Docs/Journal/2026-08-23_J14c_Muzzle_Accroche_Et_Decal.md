# Journal — 2026-08-23 (J14c) — Le muzzle tient enfin à l'arme, et l'impact laisse une trace

**Objectif de la session** : les trois retours de Louis après avoir joué le J14b.

> « juste le petit effet de muzzle il faudrait qu'il reste accroché au pistolet et non au laser qui
> est tiré. et rend le plus petit il est un peu trop imposant, sinon tout le reste est correct,
> juste ajoute un petit decal ou jsp quoi à l'impact sur les murs le sol et l'environnement, genre
> avoir un petit trou fissuré ou je ne sais pas ça peut rendre un peu de juice »

> ⚠️ **Rien n'a tourné en PIE.** Tout ce qui suit est vérifié dans l'éditeur : compilation Niagara,
> `GetStackIssues`, relecture de chaque input écrit, recomptage de nœuds avec `assert`, relecture
> pin par pin des graphes touchés, défauts relus sur le CDO **et** sur le template d'instance,
> log moteur inspecté ligne à ligne, tailles sur disque. **Aucune de ces preuves ne dit qu'un pixel
> s'affiche** (`12_PIEGES §5.117`). Je n'ai vu aucun de ces effets.

---

## 1. Le muzzle : le correctif évident était le mauvais correctif

La consigne était nette : passer de `SpawnSystemAtLocation` à `SpawnSystemAttached`. Je l'ai fait —
et si je m'étais arrêté là, **Louis aurait rejoué exactement le même bug**.

`SpawnSystemAttached` attache le **composant**. Il ne dit rien de l'espace dans lequel les
particules sont simulées. `NS_Muzzle` avait ses deux émetteurs en `bLocalSpace = false`, hérités du
template moteur : les sprites naissent à la position du canon et **restent plantés dans le monde**
pendant que le composant, lui, suit l'arme. Le comportement observable est *identique* à
`SpawnSystemAtLocation`. Zéro erreur, zéro warning, et l'asset a l'air correct partout.

Les deux émetteurs sont donc passés en `bLocalSpace = true`, valeur relue après écriture.
→ `12_PIEGES §5.133`.

**Et la spec avait tort, avec un raisonnement chiffré.** `SPEC_VFX §2` justifiait le monde-space
ainsi : *« à 4000 uu/s et 0.08 s de vie, le canon se déplace de ~3 uu — l'écart est en dessous du
seuil de perception »*. Le calcul est juste et la conclusion est fausse : il ne compte que la
**translation**. Le canon d'un FPS bouge surtout en **rotation**, et un sprite plaqué au monde
pendant qu'on tourne la souris décroche immédiatement. Le paragraphe est **barré, pas effacé** —
l'erreur de raisonnement vaut plus que sa correction.

## 2. Plus petit : ce n'était pas que le flash

`User.MainSize` est passé de **25 à 14 uu** (≈ 56 %), comme demandé, et il reste exposé en User
Parameter : c'est le curseur de Louis.

Mais les éclats partaient à **250–600 uu/s** pour **0.06–0.10 s** de vie, soit **25 à 60 uu**
parcourus. La gerbe était donc **plus large que le flash de 25 uu qu'elle accompagnait**. Réduire
le seul flash aurait laissé l'empreinte visuelle quasi inchangée. Les éclats sont réduits du **même
facteur** : taille 5–11 → 3–6 uu, rayon de sphère 6 → 3.5, vitesse 250–600 → 140–340 uu/s.
La durée de vie ne bouge pas — elle vient de la spec, pas d'un réglage de confort.

**C'est un dépassement assumé de la consigne littérale** (qui ne parlait que de `MainSize`), et il
est signalé comme tel : si Louis veut la gerbe d'origine, les cinq valeurs sont dans
`07_TUNING §16` et se remettent en une passe.

## 3. Le décal : la discrimination existait déjà, il ne fallait surtout pas en créer une deuxième

`SPEC_COMBAT §3.5` l'écrit depuis la semaine 1 :

```
ProcessHit(Hit, bHeadshot):
    if (!Hit.Actor implements BPI_Damageable):
        SpawnImpactFX(Hit); SpawnDecal(DEC_LaserScorch, Hit); return
```

Dans le graphe réel, cette ligne **est** le pin `CastFailed` du `CastToBPI_Damageable`, qui était là
depuis le J8 et **dont la sortie n'était connectée à rien**. Le décal s'y branche. Résultat :
un ennemi implémente l'interface → le cast réussit → **aucun décal sur un corps qui va se ragdoller
et se dissoudre**. Aucun booléen supplémentaire, aucun second test, aucune duplication d'état.

Vérification préalable qui rendait la chose sûre : `ProcessHit` n'est appelé que sous
`bBlockingHit == true` (`Branch` de l'`EventGraph`, relu). Donc pas de décal en l'air sur un tir à
vide, et `HitActor` est toujours valide.

**Le matériau.** `DEC_LaserScorch` — `MD_DeferredDecal`, `BLEND_Translucent`, `MSM_DefaultLit`,
**31 expressions, zéro texture**. Un trou sombre central et six fissures radiales, construites avec
un `Atan2` sur les UV recentrées : `|Sin(angle × CrackCount)|` vaut 0 au centre de chaque fissure,
un `SmoothStep` en fait des traits, et un second `SmoothStep` sur la distance les fait mourir avant
le bord du quad. Sept paramètres exposés (`CrackCount`, `CrackWidth`, `CrackReach`, `HoleRadius`,
`HoleSoftness`, `ScorchOpacity`, `ScorchRoughness`) + `ScorchColor` fixé à `OD_Navy_Ink`.

Il écrit `BaseColor` et `Roughness` : **il assombrit**. C'est la traduction directe de
`PALETTE.md §1` — sur une ville blanche en plein jour, un halo pâle n'existe pas.

**L'accumulation est bornée, et le chiffre est écrit** : `ScorchLifeSpan = 4 s` et
`Laser_FireCooldown = 0.18 s` → au plus **22 décals vivants**, quoi qu'il arrive. Fondu de sortie
sur les 1.5 dernières secondes via `SetFadeOut`.

## 4. Le piège qui aurait tout ruiné en silence

`Substrate est actif sur ce projet` (`r.Substrate=True` dans `DefaultEngine.ini`) — je ne le savais
pas en commençant, je l'ai lu dans la config avant d'écrire le matériau, sans imaginer ce que ça
impliquait pour un décal.

Sous Substrate, un `MD_DeferredDecal` n'accepte que quatre blend modes. Mon premier
`set_properties` posait `materialDomain` et `blendMode` dans le **même appel** ; l'éditeur
recompile après **chaque** propriété, et l'état transitoire `DeferredDecal + Opaque` (le défaut de
la factory) a produit :

```
LogMaterial: Warning: DEC_LaserScorch: Failed to compile Material for platform PCD3D_SM6,
Default Material will be used in game.
```

**Aucun outil MCP ne le dit.** `set_properties` → `true`. `recompile` → `null`, c'est-à-dire succès.
`get_properties` → les bonnes valeurs. Quatre lectures d'accord entre elles, toutes muettes. En jeu,
l'asset n'aurait pas été absent : il aurait été le damier gris du moteur.

Et je ne me suis pas contenté de « le warning n'est plus là ». **Sonde discriminante** : reposer
volontairement `BLEND_Opaque`, recompiler → le warning **réapparaît** (deux fois, horodaté).
Remettre `BLEND_Translucent`, recompiler → **silence**. Sans cette sonde, « pas de warning » aurait
pu vouloir dire « `recompile` n'a rien recompilé ». → `12_PIEGES §5.130`.

Trois autres pièges relevés au passage : `connect_to_output` veut `MP_BaseColor` et pas `BaseColor`
(`§5.131`, extension de `§5.125` qui ne visait que `get_property_input`) ; `DecalSize` par défaut à
`(0,0,0)` et `DestroyOwnerAfterFade` par défaut à `true` — dont le *owner* est le **`WorldSettings`
du niveau** (`§5.132`) ; et `SpawnSystemAttached` sans `bLocalSpace` (`§5.133`).

## Ce que j'ai changé, et ce que je n'ai pas touché

| Asset | Changement |
|---|---|
| `BP_LaserWeapon.PlayFireFX` | `SpawnSystemAtLocation` (muzzle) → `SpawnSystemAttached`. **31 → 31 nœuds** |
| `BP_LaserWeapon.ProcessHit` | décal sur `CastFailed`. **18 → 27 nœuds** |
| `BP_LaserWeapon` (variables) | +4 `Instance Editable` catégorie `FX` |
| `NS_Muzzle` | `MainSize` 25→14 · shards ÷1.8 · `bLocalSpace` `false`→`true` ×2 |
| `DEC_LaserScorch` | **créé** — 31 expressions |
| `BP_PlayerCharacter` | recompilé uniquement (porte le `…_CAT` de l'arme) |

**Non touchés, vérifiés par recomptage** : `EventGraph` (38), `ResolveShot` (15) de l'arme ;
et par absence totale d'appel : `NS_LaserBeam`, `NS_LaserImpact`, `NS_Headshot`, `NS_EnemyDeath`,
`NS_Dash`, `PP_SpeedLines`, `MPC_Global`, `M_Weapon_Base`, `BPC_MovementState`,
`BP_PlayerCameraManager`, `WBP_DamageFlash`, `BPC_Heat`, `BPC_Dash`.

---

## Checklist de test manuel (R8) — dans `L_Sandbox_Movement`

**Le muzzle**

1. **Tirer à l'arrêt en tournant la souris vite pendant le tir.** Le flash doit rester **collé au
   canon** pendant toute sa durée. → S'il décroche encore, ce n'est pas l'attache : c'est que
   `bLocalSpace` n'a pas pris, et c'est mesurable en une lecture.
2. **Sprinter à pleine vitesse en tirant en rafale.** Même question. C'est le cas que Louis a décrit.
3. **Est-il assez gros maintenant, ou est-il devenu invisible ?** J'ai coupé de 44 %, à l'aveugle.
   Le curseur est `NS_Muzzle` → User Parameters → `MainSize` (14). Monte/descends librement ; si tu
   changes cette valeur, dis-la-moi, je la reporte dans `07_TUNING §16`.
4. **Regarde la gerbe d'éclats séparément du flash.** J'ai aussi réduit les shards, ce que tu n'avais
   pas demandé. Si la gerbe te manque, les 5 valeurs d'origine sont dans le doc.

**Le décal** — c'est là que je suis le plus aveugle

5. **Tirer dans un mur blanc en plein soleil.** Vois-tu quelque chose ?
   → **Si tu vois un damier gris/violet** : le matériau ne compile pas, dis-le immédiatement, c'est
   `§5.130` qui est revenu.
   → **Si tu ne vois rien du tout** : soit `ScorchDecal` est nul, soit le décal est trop petit.
   → **Si tu vois un carré net** : `CrackReach` dépasse 0.48.
6. **Tirer dans le sol, puis dans un mur, puis dans une arête.** Le décal doit être **plaqué à plat
   sur la surface**, orienté par sa normale. → S'il est de travers ou étiré sur une arête, c'est
   `ScorchDecalSize.X` (la profondeur, 12) qu'il faut baisser.
7. **Regarder si ça ressemble à « un petit trou fissuré ».** C'est ta phrase, et je ne peux pas la
   juger. Les curseurs sont sur le matériau, groupe `Shape` :
   `CrackCount` 6 · `CrackWidth` 0.22 · `CrackReach` 0.40 · `HoleRadius` 0.12 · `HoleSoftness` 0.05.
   Groupe `Color` : `ScorchOpacity` 0.85.
8. **Vider un chargeur dans le même mur, puis regarder disparaître.** Les décals doivent **fondre**
   et non pop-out, et il ne doit jamais y en avoir plus d'une vingtaine.
9. 💀 **Tirer sur un Grunt, à mort, et regarder le cadavre.** **Il ne doit y avoir AUCUN décal sur
   lui.** C'est la règle la plus importante de ce lot. → S'il y en a un, le cast ne se comporte pas
   comme je l'ai lu, et il faut une sonde, pas une hypothèse.
10. **Headshot un ennemi.** Le gros effet headshot doit être **inchangé**, et toujours sans décal.

**Non-régression du J14b, que tu as validé**

11. Les deux sons de tir, le son d'impact, le faisceau, l'anneau d'impact au mur, l'effet de mort,
    l'anneau de dash, le ragdoll, le dissolve : **rien de tout ça ne doit avoir bougé.**

## Vérifications de fin de session

- [x] `NS_Muzzle` : `GetStackIssues` **0 erreur / 0 warning**, `GetSystemCompileState` `UpToDate`
- [x] Chaque valeur Niagara écrite a été **relue** (`MainSize`, 5 réglages de shards, `bLocalSpace` ×2)
- [x] Le lien `InitializeParticle.Uniform Sprite Size ← User.MainSize` **a survécu** à la réécriture
      du User Parameter (relu explicitement — c'était le risque de `AddUserVariables` sur un nom existant)
- [x] `PlayFireFX` **31 → 31** et `ProcessHit` **18 → 27**, `assert` avant/après ; `EventGraph` 38 et
      `ResolveShot` 15 inchangés ; tally des `type_id` sans doublon inattendu (`12_PIEGES §2.2c`)
- [x] Chaque pin des 9 nœuds neufs relu : source, valeur littérale, et `self` alimenté **directement**
      par la variable voulue (`12_PIEGES §2.21`)
- [x] `DEC_LaserScorch` : 31 expressions relues une à une ; `MP_BaseColor` / `MP_Opacity` /
      `MP_Roughness` relus **connectés** par `get_property_input`
- [x] **Log moteur inspecté** : plus aucun `Failed to compile Material`, prouvé par sonde
      discriminante (blend fautif → warning ; blend correct → silence)
- [x] `BP_LaserWeapon` et `BP_PlayerCharacter` recompilés en **`warnings_as_errors`**, zéro warning
- [x] Défauts relus sur le **CDO** et sur le **`…_CAT`** après recompilation ; `find_actors` →
      **zéro** instance de `BP_LaserWeapon` placée en niveau (rien d'autre à écrire, `§5.127`)
- [x] Assets sauvegardés, tailles disque relevées, `git status` : **aucun fichier collatéral**
- [ ] **Aucune seconde de jeu réel.** Rien n'a tourné en PIE
- [ ] Commit — **en attente du playtest de Louis (R10)**
