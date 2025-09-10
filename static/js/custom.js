$(function () {
  // Main Menu JS
  $(window).scroll(function () {
    if ($(this).scrollTop() < 50) {
      $("nav").removeClass("site-top-nav");
      $("#back-to-top").fadeOut();
    } else {
      $("nav").addClass("site-top-nav");
      $("#back-to-top").fadeIn();
    }
  });

  // Shopping Cart Toggle
  $("#shopping-cart").on("click", function () {
    $("#cart-content").toggle("blind", "", 500);
  });

  // Back-To-Top Button
  $("#back-to-top").click(function (event) {
    event.preventDefault();
    $("html, body").animate({ scrollTop: 0 }, 1000);
  });

  // Delete Cart Item
  $(document).on("click", ".btn-delete", function (event) {
    event.preventDefault();
    $(this).closest("tr").remove();
    updateCart();
  });

  // Update Cart (total + badge)
  function updateCart() {
    let total = 0;
    let itemCount = 0;

    $("#cart-content tr").each(function () {
      const priceCell = $(this).find("td:nth-child(5)").text().replace("$", "").trim();
      if (priceCell) {
        const rowTotal = parseFloat(priceCell);
        if (!isNaN(rowTotal)) {
          total += rowTotal;
          itemCount++;
        }
      }
    });

    // Update total row
    $("#cart-content tr:last th:nth-child(2)").text("$" + total.toFixed(2));

    // Update badge
    $(".badge").text(itemCount);
  }

  // Run once on page load
  updateCart();
});
