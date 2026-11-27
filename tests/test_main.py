from tech_news_daily import __main__ as main_mod
from tech_news_daily.models import OutgoingMessage

MENSAJES = [OutgoingMessage("Texto del resumen", "https://img.example/foto.jpg")]


def preparar(monkeypatch):
    monkeypatch.setattr(main_mod, "load_environment", lambda: {})
    monkeypatch.setattr(main_mod, "fetch", lambda feeds: [])
    monkeypatch.setattr(main_mod, "select", lambda *args, **kwargs: [])
    monkeypatch.setattr(main_mod, "format_messages", lambda *args, **kwargs: MENSAJES)


def test_dry_run_muestra_el_texto_y_el_marcador_de_foto(capsys, monkeypatch):
    preparar(monkeypatch)

    main_mod.main(["--dry-run"])

    salida = capsys.readouterr().out
    assert "Texto del resumen" in salida
    assert "[foto] https://img.example/foto.jpg" in salida


def test_dry_run_redacta_la_foto_y_es_imprimible_en_cp1252(capsys, monkeypatch):
    preparar(monkeypatch)
    mensaje = OutgoingMessage(
        "Texto con 😀", "https://usuario:clave@img.example/foto.jpg?token=secreto"
    )
    monkeypatch.setattr(main_mod, "format_messages", lambda *args, **kwargs: [mensaje])

    main_mod.main(["--dry-run"])

    salida = capsys.readouterr().out
    salida.encode("cp1252")
    assert "secreto" not in salida
    assert "clave" not in salida
    assert "[foto] https://img.example/foto.jpg" in salida


def test_envia_mensajes_salientes_a_cada_notificador(monkeypatch):
    enviados = []

    class NotificadorFalso:
        def send(self, mensaje):
            enviados.append(mensaje)

    preparar(monkeypatch)
    monkeypatch.setattr(
        main_mod, "get_notifiers", lambda names, config: [NotificadorFalso()]
    )

    main_mod.main([])

    assert enviados == MENSAJES
