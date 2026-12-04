(function () {
  var chips = document.querySelectorAll('.chip');
  var cards = document.querySelectorAll('.card');

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      var cat = chip.dataset.cat;
      chips.forEach(function (c) { c.setAttribute('aria-pressed', String(c === chip)); });
      cards.forEach(function (card) { card.hidden = !(cat === 'all' || card.dataset.cat === cat); });
    });
  });

  document.querySelectorAll('.cat-tile').forEach(function (tile) {
    tile.addEventListener('click', function () {
      var chip = document.querySelector('.chip[data-cat="' + tile.dataset.go + '"]');
      if (chip) chip.click();
    });
  });

  var dlg = document.getElementById('product');
  if (!dlg || typeof dlg.showModal !== 'function') return;

  function set(id, value) { document.getElementById(id).textContent = value; }

  function openCard(card) {
    var d = card.dataset;
    var img = document.getElementById('p-img');
    img.src = d.img;
    img.alt = d.name;
    set('p-cat', d.cat);
    set('p-name', d.name);
    set('p-price', d.price);
    set('p-making', d.making);
    set('p-code', d.code);
    document.getElementById('p-order').href = d.wa;
    dlg.showModal();
  }

  cards.forEach(function (card) {
    card.querySelector('.card-img').addEventListener('click', function () { openCard(card); });
  });
  dlg.querySelector('.close').addEventListener('click', function () { dlg.close(); });
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
})();
