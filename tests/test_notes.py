def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_create_and_get(client):
    r = client.post("/notes", json={"title": "Réunion", "body": "Ordre du jour"})
    assert r.status_code == 201
    note_id = r.get_json()["id"]
    assert client.get(f"/notes/{note_id}").get_json()["title"] == "Réunion"


def test_title_required(client):
    assert client.post("/notes", json={"body": "sans titre"}).status_code == 400


def test_not_found(client):
    assert client.get("/notes/999").status_code == 404


def test_search(client):
    client.post("/notes", json={"title": "Courses"})
    client.post("/notes", json={"title": "Cours DevSecOps"})
    client.post("/notes", json={"title": "Sport"})
    titles = [n["title"] for n in client.get("/notes/search?q=Cour").get_json()]
    assert titles == ["Courses", "Cours DevSecOps"]


def test_import_yaml(client):
    payload = "- title: Note A\n  body: texte\n- title: Note B\n"
    r = client.post("/notes/import", data=payload)
    assert r.status_code == 201
    assert r.get_json() == {"imported": 2}
    assert len(client.get("/notes").get_json()) == 2


def test_search_sqli(client):
    for t in ("Courses", "Sport", "Secret RH"):
        client.post("/notes", json={"title": t})
    # Charge de l'énoncé + variante qui exploite réellement l'ancienne concaténation
    for payload in ("x' OR '1'='1", "x' OR 1=1 --"):
        r = client.get("/notes/search", query_string={"q": payload})
        assert r.status_code == 200
        assert r.get_json() == []


def test_import_yaml_invalide(client):
    assert client.post("/notes/import", data="- title: [non fermé").status_code == 400


def test_import_yaml_objet_python_refuse(client):
    # Avec yaml.Loader, ce tag exécute os.getcwd() à l'import ; safe_load le refuse
    payload = "- title: !!python/object/apply:os.getcwd []\n"
    assert client.post("/notes/import", data=payload).status_code == 400
    assert client.get("/notes").get_json() == []


def test_security_headers_on_api_and_errors(client):
    # Les en-têtes doivent être présents sur l'API… et sur les pages d'erreur,
    # les seules que le scan ZAP baseline a découvertes.
    for url in ("/notes", "/page-inexistante"):
        r = client.get(url)
        assert r.headers["Content-Security-Policy"] == (
            "default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
        )
        assert r.headers["X-Frame-Options"] == "DENY"
        assert r.headers["X-Content-Type-Options"] == "nosniff"
