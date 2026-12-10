# Labo : déboguer slot-enhanced en direct sur la console

Pour une session (Claude Code ou toi) lancée sur un PC du même Wi-Fi que la console.

## 1. Ouvrir l'accès SSH (une fois)

1. La console doit être en **v2.1.1 ou plus** (*Réglages > Système > Mises à jour*).
2. Sur le PC, crée une clé réservée au labo :
   `ssh-keygen -t ed25519 -f ~/.ssh/slot_lab -N ""`
3. Mets le contenu de `~/.ssh/slot_lab.pub` dans `Config/ssh/authorized_keys` sur la carte, de l'une de ces deux façons :
   - par le serveur de la console (*Réglages > Réseau > Serveur*, ouvrir l'adresse affichée dans un navigateur, taper le code PIN) ;
   - en mettant la carte SD dans le PC.
4. Redémarre la console (ou lance un jeu puis reviens : `launch_frontend.sh` relance le serveur SSH à chaque démarrage de slot).
5. Connecte-toi : `ssh -p 2222 -i ~/.ssh/slot_lab root@<IP de la console>`. Pour l'IP, prends l'adresse affichée par *Réglages > Réseau > Serveur*, ou celle de la console dans la liste des appareils de ta box.

Le serveur SSH est Dropbear (`System/dev/dropbearmulti`), sur le port **2222** : le port 22 est pris par le SSH de BaseOS lui-même (mot de passe `root` tant que `ssh_password` n'est pas réglé dans `baseos.conf` ; à changer). Le nôtre accepte uniquement les clés, jamais les mots de passe (`-s`). Son journal est `Logs/ssh.log`. Pour le couper, supprime `Config/ssh/authorized_keys`.

Copier un fichier vers la console (la console n'a ni sftp ni scp côté serveur) :
`ssh -p 2222 -i ~/.ssh/slot_lab root@IP "cat > /mnt/sdcard/chemin" < fichier`

## 2. Où regarder

| Quoi | Où, sur la console |
|---|---|
| Carte SD | `/mnt/sdcard` |
| Journal de slot | `/mnt/sdcard/Logs/slot.log` (et `slot.log.1` pour le lancement précédent) |
| Démarrages, mises à jour, passage à PPSSPP | `/mnt/sdcard/Logs/slot-session.log` |
| Sortie de PPSSPP | `/mnt/sdcard/Logs/external.log` |
| Lanceur | `/mnt/sdcard/System/launch_frontend.sh` |
| Passage d'un jeu PSP à PPSSPP | `/mnt/sdcard/System/external/psp.sh` (note laissée par slot dans `/run/slot-external`) |
| PPSSPP autonome | `/mnt/sdcard/System/PPSSPP/` (`PPSSPPSDL`, `lib/`, `assets/`) |
| Réglages et sauvegardes PPSSPP | `/mnt/sdcard/Saves/PSP/` (`SYSTEM/ppsspp.ini`, `SYSTEM/controls.ini`, `SAVEDATA/`). Le PPSSPP d'Anbernic a son Memory Stick écrit en dur, `/mnt/vendor/deep/ppsspp` (mémoire interne), sans tenir compte de `XDG_CONFIG_HOME` : `psp.sh` fait de `/mnt/vendor/deep/ppsspp/PSP` un lien vers `Saves/PSP`, et y copie une fois les réglages livrés dans `System/PPSSPP/PSP/SYSTEM` |
| PPSSPP marqué en panne (slot rejoue alors la PSP sur son cœur) | `/mnt/sdcard/System/PPSSPP/broken` |

Suivre PPSSPP en direct : lance le jeu PSP depuis l'étagère, puis
`tail -f /mnt/sdcard/Logs/external.log`

slot coupe le Wi-Fi dès qu'un jeu entre dans la fente. Quand le SSH est activé
(`Config/ssh/authorized_keys`), `psp.sh` le rallume pendant que PPSSPP tourne : compte une
quinzaine de secondes après le lancement avant que la console réponde de nouveau.

## 3. Problèmes ouverts

- **PPSSPP se bloque à la boîte « sauvegarder sur le Memory Stick ? »** d'un jeu. À vérifier :
  - `Logs/external.log` ;
  - les droits d'écriture et la place dans `System/PPSSPP/PSP/SAVEDATA` ;
  - `ButtonPreference` dans `ppsspp.ini` (`0` : c'est Rond qui valide) ;
  - le mappage des boutons dans `controls.ini` ;
  - les polices `assets/flash0/font`.
- **UMD :** depuis la v2.1.1, l'UMD doit entrer dans la fente avant que PPSSPP prenne le relais. Dans `slot.log`, la ligne `slot: psp: handing … to PPSSPP` doit venir après l'animation.

## 4. Construire et publier

Le code est sur https://github.com/Mikasway/slot-enhanced. Le binaire `slot` pour la console se construit sous Linux (voir *Développement* dans le README et `tools/make-enhanced-release.sh`). Pour essayer un binaire sans publier de version, remplace `/mnt/sdcard/System/slot`, puis redémarre slot.
