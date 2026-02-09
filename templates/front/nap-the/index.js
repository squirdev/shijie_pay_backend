const networkImages = document.querySelectorAll(".network-selection img");
let selectedNetwork = null;

networkImages.forEach((image) => {
  image.addEventListener("click", () => {
    networkImages.forEach((img) => img.classList.remove("selected"));
    image.classList.add("selected");
    selectedNetwork = image.id;
  });
});

function isValidSerialNumber(serialNumber, network) {
  const patterns = {
    viettel: /^\d{11}$/,
    mobifone: /^\d{15}$/,
    vietnamobile: /^\d{11}$/,
    vinaphone: /^\d{14}$/,
  };

  return patterns[network].test(serialNumber);
}

function isValidCardNumber(cardNumber, network) {
  const patterns = {
    viettel: /^\d{13}$/,
    mobifone: /^\d{12}$/,
    vietnamobile: /^\d{12}$/,
    vinaphone: /^\d{14}$/,
  };

  return patterns[network].test(cardNumber);
}

document
  .getElementById("submitBtn")
  .addEventListener("click", function (event) {
    event.preventDefault();

    let serialNumber = document.getElementById("serialNumber").value;
    let cardNumber = document.getElementById("cardNumber").value;

    let serialError = document.getElementById("serialError");
    let cardError = document.getElementById("cardError");

    let isValid = true;

    if (selectedNetwork === null) {
      alert("Hãy chọn nhà mạng!");
      isValid = false;
    } else {
      if (serialNumber === "") {
        serialError.style.display = "block";
        isValid = false;
      } else if (!isValidSerialNumber(serialNumber, selectedNetwork)) {
        serialError.textContent = "* Số Seri không hợp lệ";
        serialError.style.display = "block";
        isValid = false;
      } else {
        serialError.style.display = "none";
      }

      if (cardNumber === "") {
        cardError.style.display = "block";
        isValid = false;
      } else if (!isValidCardNumber(cardNumber, selectedNetwork)) {
        cardError.textContent = "* Số thẻ không hợp lệ";
        cardError.style.display = "block";
        isValid = false;
      } else {
        cardError.style.display = "none";
      }
    }

    if (isValid) {
      serialError.style.display = "none";
      cardError.style.display = "none";
      alert("Nhập đúng thông tin, Nạp thẻ thành công!");
    }
  });
