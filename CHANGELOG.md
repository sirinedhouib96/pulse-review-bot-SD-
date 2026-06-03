# Changelog

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Toute MR qui change un comportement public **doit** ajouter une entrée sous `[Unreleased]`.

## [Unreleased]

### Added
- `util.clamp_score` : borne un score de priorite.

## [0.1.0] - 2026-06-01

### Added
- Service `scorer` : calcul de priorité d'une tâche.
- Service `api` : stockage SQLite des tâches (requêtes paramétrées).
- Service `notifier` : formatage des notifications.
