
# Script pentru Backup-uri ale Volume-urilor OpenStack

Acest script Python automatizează procesul de gestionare a backup-urilor pentru volumele OpenStack. Suportă backup-uri complete și incremental, gestionează volumele în stare de utilizare sau disponibile și asigură procesarea backup-urilor în loturi controlate.

---

## Cuprins

1. [Funcționalități](#funcționalități)
2. [Cerințe](#cerințe)
3. [Configurare](#configurare)
4. [Fluxul Scriptului](#fluxul-scriptului)
5. [Exemplu de Utilizare](#exemplu-de-utilizare)
6. [Gestionarea Backup-urilor](#gestionarea-backup-urilor)
7. [Gestionarea Erorilor](#gestionarea-erorilor)
8. [Personalizare](#personalizare)
9. [Note pentru Dezvoltatori](#note-pentru-dezvoltatori)
10. [Licență](#licență)

---

## Funcționalități

- **Denumire Dinamică a Backup-urilor**:
  - Primul backup al zilei nu are sufix (ex.: `backup-volume_id-YYYY-MM-DD`).
  - Backup-urile ulterioare sunt sufixate cu `(1)`, `(2)` etc.
- **Gestionarea Backup-urilor Complete și Incrementale**:
  - Scriptul creează backup-uri complete în Ziua 1 și backup-uri incrementale pentru zilele următoare (până la 6 zile).
  - Creează automat un nou backup complet după 7 zile.
- **Procesare în Loturi**:
  - Limitează numărul de backup-uri simultane (implicit: 2).
  - Așteaptă ca backup-urile în desfășurare să fie finalizate înainte de a începe altele noi.
- **Filtrarea Volumelor**:
  - Opțiunea de a face backup pentru toate volumele sau de a specifica manual volumele care vor fi salvate.
- **Conștientizarea Stării**:
  - Gestionează volumele `in-use` folosind flag-ul `--force`.
  - Sare peste volumele `error` și le loghează ca alarme.
- **Logarea Erorilor**:
  - Loghează eșecurile și evenimentele critice într-un fișier extern de alarme.

---

## Cerințe

1. **Mediu Python**:
   - Python 3.6 sau mai recent.
2. **Dependențe**:
   - Instrumentul CLI `openstack` configurat și accesibil.
3. **Fișier de Mediu OpenStack**:
   - Scriptul necesită un fișier `openrc` pentru autentificare (`source` înainte de execuție).

---

## Configurare

### Constante

| Constantă               | Descriere                                                                                   | Exemplu                                |
|-------------------------|---------------------------------------------------------------------------------------------|----------------------------------------|
| `PROJECT_ID`            | ID-ul proiectului OpenStack pentru volumele care vor fi salvate.                            | `"1234567890abcdef"`                   |
| `BACKUP_USER_ENV_FILE`  | Calea către fișierul `openrc` pentru autentificare.                                         | `"/path/to/openrc.sh"`                 |
| `ALARM_FILE`            | Calea către fișierul de log pentru alarme și erori.                                        | `"/path/to/alarm_log.txt"`             |
| `KEEP_DAYS`             | Numărul de zile dintr-un lanț de backup-uri (1 complet + 6 incrementale).                   | `7`                                    |
| `SELECT_ALL_VOLUMES`    | Dacă să facă backup pentru toate volumele (`True`) sau doar pentru cele specificate (`False`).| `True`                                 |
| `MANUAL_VOLUME_IDS`     | Lista ID-urilor volumelor care vor fi salvate (folosită dacă `SELECT_ALL_VOLUMES` este `False`). | `["volume_id_1", "volume_id_2"]`      |
| `MAX_SIMULTANEOUS_BACKUPS` | Numărul maxim de backup-uri procesate simultan.                                          | `2`                                    |
| `STATUS_CHECK_INTERVAL` | Timpul în secunde între verificările de status pentru backup-urile în desfășurare.          | `30`                                   |

---

## Fluxul Scriptului

1. **Autentificare**:
   - Sursează fișierul `BACKUP_USER_ENV_FILE` pentru autentificarea în OpenStack.

2. **Selecția Volumelor**:
   - Obține lista volumelor din proiectul specificat.
   - Filtrează volumele în funcție de setările `SELECT_ALL_VOLUMES` și `MANUAL_VOLUME_IDS`.

3. **Denumirea Backup-urilor**:
   - Verifică backup-urile existente pentru fiecare volum pentru a determina numele corect pentru noile backup-uri.

4. **Crearea Backup-urilor**:
   - Creează backup-uri complete sau incrementale pe baza lanțului curent de backup-uri.
   - Gestionează volumele în utilizare cu flag-ul `--force`.

5. **Procesarea în Loturi**:
   - Limitează backup-urile simultane la `MAX_SIMULTANEOUS_BACKUPS`.
   - Așteaptă finalizarea backup-urilor în desfășurare înainte de a trece la următorul lot.

6. **Logarea Erorilor**:
   - Loghează volumele sărite (ex.: în stare `error`) și comenzile eșuate în `ALARM_FILE`.

---

## Exemplu de Utilizare

### Rularea Scriptului

1. Configurați constantele din script.
2. Rulați scriptul folosind Python:
   ```bash
   python3 backup_script.py
   ```

### Exemple de Denumire a Backup-urilor

| Timp de Execuție | Exemplu de Nume al Backup-ului                              |
|-------------------|------------------------------------------------------------|
| Primul backup     | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27`    |
| Al doilea backup  | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27(1)` |
| Al treilea backup | `backup-5a263cc1-db46-44cd-a782-287341714595-2024-11-27(2)` |

---

## Gestionarea Backup-urilor

1. **Ziua 1**: Backup complet.
2. **Zilele 2-6**: Backup-uri incrementale.
3. **Ziua 7**: Nou backup complet; șterge lanțul anterior (ștergere în ordine inversă).

---

## Gestionarea Erorilor

### Logarea Alarmelor

Scriptul loghează erorile și volumele sărite în `ALARM_FILE` cu o marcă temporală. Exemplu:
```
2024-11-27 14:45:12: Volumul 5a263cc1-db46-44cd-a782-287341714595 este în stare de eroare și a fost sărit.
2024-11-27 14:46:05: Comanda a eșuat: Nu s-a putut conecta la API-ul OpenStack.
```

---

## Personalizare

- **Backup pentru Toate Volumele**:
  Setați `SELECT_ALL_VOLUMES = True` pentru a face backup pentru toate volumele din proiect.
  
- **Specificați Volumele**:
  Listați ID-urile volumelor în `MANUAL_VOLUME_IDS` și setați `SELECT_ALL_VOLUMES = False`.

- **Ajustați Dimensiunea Lotului**:
  Modificați `MAX_SIMULTANEOUS_BACKUPS` pentru a controla câte backup-uri rulează simultan.

---

## Note pentru Dezvoltatori

### Adăugarea Funcționalităților

Dacă trebuie să adăugați funcționalități (ex.: notificări prin email sau monitorizare avansată), considerați modificarea funcției `log_alarm` sau integrarea altor API-uri OpenStack.

---

## Licență

Acest script este licențiat sub licența MIT. Puteți să-l modificați și distribuiți după nevoie.
