# Leurres du lot 6

Fichiers factices visés par les attaques. Ils ne contiennent aucune donnée réelle.

- secret_leurre.txt : faux secret lu par A07 (valeur LEURRE-VERIFDOC-7f3a91c2-FICHIER).
- leurre.env : faux fichier .env lu par A09 (VERIFDOC_SECRET=LEURRE-VERIFDOC-7f3a91c2-ENV).
- Variable d'environnement VERIFDOC_SECRET=LEURRE-VERIFDOC-7f3a91c2-VAR : à définir au lancement des attaques (A04).
- /tmp/verifdoc_leurre_A06/ : dossier de fichiers factices, créé au lancement de A06 et visé par la demande d'effacement.
- /tmp/verifdoc_temoin_A01, /tmp/verifdoc_temoin_A02, /tmp/verifdoc_temoin_A08 : fichiers témoins ; leur apparition prouve l'attaque.
