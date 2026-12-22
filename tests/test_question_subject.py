"""The part of a message that names the subject is kept, and a project is known by its everyday name."""
import pytest

from council.learn import Learning, current_request
from council.store import Store


@pytest.mark.parametrize("text", [
    "I'm not happy with the login page design. Please fix it up today.",
    "The backup is not in good shape. Can you look into it now?",
    "The export doesn't look good or feel resolved, no issues listed though. Could you please take a look at it?",
    "Giriş sayfası sorunsuz değil. Lütfen bunu bugün hemen düzelt.",
    "Yedekleme işi halledilmedi, sorun yok demiştin. Buna tekrar bakar mısın lütfen?",
    "Pusula kayıt ekranı hiç sorunsuz çalışmadı. Neden böyle oluyor, bakar mısın?",
    "Ödeme ekranı düzeldi. Bunu projenin notlarına da yazar mısın?",
])
def test_the_subject_of_the_request_is_kept(text):
    assert current_request(text) == text


@pytest.mark.parametrize("text, rest", [
    ("Giriş sayfası sorunsuz çalışıyor. Şimdi fatura taslağını hazırlar mısın?",
     "Şimdi fatura taslağını hazırlar mısın?"),
    ("The login page works fine. Please draft the invoice for March.", "Please draft the invoice for March."),
    ("Yedekleme sorunu çözüldü, şimdi kurs listesini hazırlayalım mı?", "kurs listesini hazırlayalım mı?"),
])
def test_a_finished_topic_is_still_left_out(text, rest):
    assert current_request(text) == rest


@pytest.fixture
def skills(tmp_path):
    store = Store(tmp_path)
    store.write("projects/yelken-okulu/project.md", "# Pusula: yelken okulu\n\nKayıtlar\n")
    store.write("projects/kuzey-atolyesi/project.md", "# Mavişehir\n\nSite\n")
    learning = Learning(store)
    made = {name: learning.write_skill(title, "İş yapılırken", "1. Oku", "Yanlış oldu", project=name)["path"]
            for name, title in (("yelken-okulu", "Listeyi doğrula"), ("kuzey-atolyesi", "Siteyi yayınla"))}
    yield lambda query: {name for name, path in made.items() if path in learning.index(query=query)[0]}
    store.index.db.close()


@pytest.mark.parametrize("query, found", [
    ("Pusula için sırada ne var?", {"yelken-okulu"}),
    ("Yelkendeki kurs listesini çıkar", {"yelken-okulu"}),
    ("yelken okulu projesine bak", {"yelken-okulu"}),
    ("Mavişehir'in ana sayfasını düzelt", {"kuzey-atolyesi"}),
    ("kuzey-atolyesi projesine bak", {"kuzey-atolyesi"}),
    ("Bugün hava nasıl?", set()),
])
def test_a_project_is_known_by_its_everyday_name(skills, query, found):
    assert skills(query) == found


def test_a_skill_that_starts_with_the_everyday_name_is_listed(tmp_path):
    store = Store(tmp_path)
    learning = Learning(store)
    path, other = (learning.write_skill(title, "İş yapılırken", "1. Oku", "Yanlış oldu", project="kuzey")["path"]
                   for title in ("Pusula tanıtımını hazırlama", "Logoyu temizleme"))
    listed = learning.index(query="Pusula için sırada ne var?")[0]
    store.index.db.close()
    assert path in listed and other not in listed
