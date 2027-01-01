# pigFirefox — logo 2027
Artwork validated by Jean, 1 January 2027. The system package includes the
256 px RGBA icon and a user-session migration. Existing pigFirefox artwork,
known themed aliases and pigHub's signature bank are updated without modifying
Firefox, browser profiles, bookmarks, browser defaults or other applications.

The user service is scheduled on login and started for active user managers
after installation, with an additional 15-minute reconciliation timer.
Existing icons are backed up in the user's state directory. Live X11 window
icon refresh is best-effort; already-running programs may cache artwork until
their next refresh or reopening. Legacy custom icons outside recognised
pigOSx paths are not overwritten. Static migration and reproducibility tests
do not attest to a visual check on the two physical PCs.


## 1.1.0 — trois variantes personnelles

Dans le menu Cinnamon, ouvrez **Personnaliser pigFirefox** : Original (violet),
Bleu roi ou Bleu & rose. L'aperçu radio n'applique rien avant le clic sur
**Valider ce logo**. Annuler laisse la préférence intacte. La sélection est
enregistrée localement dans XDG_DATA_HOME/pigFirefox/icon-choice ; elle est
indépendante des autres PC et l'original reste le défaut pour les installations
existantes. Le service utilisateur et la réconciliation pigHub 0.1.10 respectent
cette préférence. Le navigateur et ses données ne sont pas modifiés.
