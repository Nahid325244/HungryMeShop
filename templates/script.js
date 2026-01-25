checkUserStatus();

window.addEventListener("load", updateScrollButtons);
window.addEventListener("resize", updateScrollButtons);
document.addEventListener('DOMContentLoaded', startCountdown);
const dealsScroll = document.getElementById("dealsScroll");
if (dealsScroll) {
  dealsScroll.addEventListener("scroll", updateScrollButtons);
}

document.addEventListener("DOMContentLoaded", () => {
  const toggleBtn = document.getElementById("language-toggle");
  const dropdown = document.getElementById("language-dropdown");
  const currentFlag = document.getElementById("current-flag");
  const currentLang = document.getElementById("current-lang");

  const savedLang = localStorage.getItem("selectedLanguage");
  if (savedLang) {
    const li = dropdown.querySelector(`li[data-lang="${savedLang}"]`);
    if (li) {
      currentFlag.src = li.dataset.flag;
      currentLang.textContent = li.dataset.label;
    }
  }

  toggleBtn.addEventListener("click", () => {
    dropdown.classList.toggle("show");
  });

  dropdown.querySelectorAll("li").forEach(item => {
    item.addEventListener("click", () => {
      const lang = item.dataset.lang;
      const label = item.dataset.label;
      const flag = item.dataset.flag;

      currentFlag.src = flag;
      currentLang.textContent = label;

      localStorage.setItem("selectedLanguage", lang);

      dropdown.classList.remove("show");
    });
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".language-selector")) {
      dropdown.classList.remove("show");
    }
  });

});

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  sidebar.classList.toggle('active');
  overlay.classList.toggle('active');
}

function handleSignup(event) {
  event.preventDefault();
  const form = event.target;
  const data = {
    name: form.name.value,
    email: form.email.value,
    phone: form.phone.value,
    address: form.address.value,
    password: form.password.value,
  };

  fetch('/api/signup/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken'),
    },
    body: JSON.stringify(data),
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        sessionStorage.setItem("successMessage", "✅ Signup successful! Please log in.");
        openModal('login');
      } else {
        const message = data.error || "❌ Sign Up failed";
        showPopup(message, "error");
      }
    });
}

function handleLogin(event) {
  event.preventDefault();
  const form = event.target;
  const data = {
    email: form.email.value,
    password: form.password.value
  };

  fetch('/api/login/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify(data)
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        const loginTime = new Date().getTime();
        sessionStorage.setItem("isLoggedIn", "true");
        sessionStorage.setItem("loginTime", loginTime);

        sessionStorage.setItem("successMessage", "✅ Successfully Logged In");
        window.location.reload();
      } else {
        showPopup("❌ Login failed", "error");
      }
    });
}

setInterval(() => {
  const isLoggedIn = sessionStorage.getItem("isLoggedIn");
  if (!isLoggedIn) return;

  const loginTime = sessionStorage.getItem("loginTime");
  const currentTime = new Date().getTime();
  const elapsed = currentTime - loginTime;
  const maxSessionDuration = 12 * 60 * 60 * 1000;

  if (loginTime && elapsed > maxSessionDuration) {
    sessionStorage.clear();
    showPopup("⏳ Your session has expired. You are now logged out.", "error");
    logoutUser();
  }
}, 10000);

function showPopup(message, type = "success") {
  const popup = document.getElementById("popup-message");

  popup.style.backgroundColor = type === "error" ? "white" : "#4caf50";
  popup.style.color = type === "error" ? "#ff3434" : "white";
  popup.textContent = message;

  popup.classList.remove("hidden");
  popup.classList.add("show");

  setTimeout(() => {
    popup.classList.remove("show");
    setTimeout(() => {
      popup.classList.add("hidden");
    }, 400);
  }, 3000);
}

function openModal(type) {
  const modal = document.getElementById("modal");
  const formContainer = document.getElementById("form-container");

  if (type === "login") {
    formContainer.innerHTML = `
      <form class="form-box" id="loginForm">
        <h2><i class="fa-solid fa-right-to-bracket"></i> Login</h2>
        <p>Welcome back! Please login to continue.</p>
        
        <div class="input-group">
          <i class="fa-solid fa-envelope"></i>
          <input type="email" name="email" placeholder="Email" required />
        </div>
        <div class="input-group">
          <i class="fa-solid fa-lock"></i>
          <input type="password" name="password" placeholder="Password" required />
        </div>
        
        <div class="options">
          <label class="remember">
            <input type="checkbox" /> Remember Me
          </label>
        </div>
        
        <button type="submit"><i class="fa-solid fa-sign-in-alt"></i> Login</button>
        
        <div class="social-login">
        <button type="button" class="google"><i class="fab fa-google"></i> Continue with Google</button>
        <button type="button" class="facebook"><i class="fab fa-facebook-f"></i> Continue with Facebook</button>
        </div>
      </form>
    `;
    setTimeout(() => {
      document.getElementById("loginForm").addEventListener("submit", handleLogin);
    }, 0);

  } else if (type === "signup") {
    formContainer.innerHTML = `
    <form class="form-box" id="signupForm">
      <h2><i class="fa-solid fa-user-plus"></i> Sign Up</h2>
      <p>Create your account to get started</p>

      <div class="input-group">
        <i class="fa-solid fa-user"></i>
        <input type="text" name="name" placeholder="Full Name" required />
      </div>
      <div class="input-group">
        <i class="fa-solid fa-envelope"></i>
        <input type="email" name="email" placeholder="Email" required />
      </div>
      <div class="input-group">
        <i class="fa-solid fa-phone"></i>
        <input type="text" name="phone" placeholder="Phone(e.g. +8801xxxxxxxxx)" required />
      </div>
      <div class="input-group">
        <i class="fa-solid fa-location-dot"></i>
        <input type="text" name="address" placeholder="Address" required />
      </div>
      <div class="input-group">
        <i class="fa-solid fa-lock"></i>
        <input type="password" name="password" placeholder="Password" required />
      </div>

      <button type="submit"><i class="fa-solid fa-user-check"></i> Sign Up</button>

      <div class="social-login">
      <button type="button" class="google"><i class="fab fa-google"></i> Sign Up with Google</button>
      <button type="button" class="facebook"><i class="fab fa-facebook-f"></i> Sign Up with Facebook</button>
      </div>
    </form>
  `;
    setTimeout(() => {
      const signupForm = document.getElementById("signupForm");
      if (signupForm) {
        signupForm.addEventListener("submit", handleSignup);
      } else {
        console.warn("signupForm not found");
      }
    }, 0);
  }


  modal.style.display = "flex";
}

function checkUserStatus() {
  fetch('/api/user-status/')
    .then(res => res.json())
    .then(data => {
      const menu = document.querySelector('.menu');
      const container = document.getElementById('shop-history-btn');
      const container1 = document.getElementById('menu-btn');
      const container2 = document.getElementById('rider-btn');
      const container3 = document.getElementById('editShopInfo');
      const container4 = document.getElementById('editRiderInfo');
      if (data.authenticated) {
        menu.innerHTML = `
                <span class="username">👤 ${data.name}</span>
                <button onclick="logoutUser()" class="access-button login-out">Logout</button>
            `;

        fetch('/api/shop-info/')
          .then(res => res.json())
          .then(data => {
            if (data.shop_id) {
              container.style.display = "inline-flex";
              container1.style.display = "inline-flex";
              container3.style.display = "inline-flex";
            } else {
              container.style.display = "none";
              container1.style.display = "none";
              container3.style.display = "none";
            }
          })
          .catch(err => {
            console.error("Failed to load shop info:", err);
          });

        fetch('/api/rider-info/')
          .then(res => res.json())
          .then(data => {
            if (data.rider_id) {
              if (data.status === "approved") {
                container2.style.display = "inline-flex";
                container4.style.display = "inline-flex";
              }
            } else {
              container2.style.display = "none";
              container4.style.display = "none";
            }
          })
          .catch(err => console.error("Failed to load rider info:", err));

      } else {
        menu.innerHTML = `
                <button type="button" class="access-button login" onclick="openModal('login')">Log In</button>
                <button type="button" class="access-button signup" onclick="openModal('signup')">Sign Up</button>
            `;
        container.style.display = "none";
        container1.style.display = "none";
        container2.style.display = "none";
        container3.style.display = "none";
        container4.style.display = "none";
      }
    });
}

function logoutUser() {
  fetch('/api/logout/', {
    method: 'POST',
    headers: {
      'X-CSRFToken': getCookie('csrftoken')
    }
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showPopup("✅ Successfully Logged Out");
        setTimeout(() => window.location.href = "/", 1500);
      }
    });
}

function closeModal() {
  document.getElementById("modal").style.display = "none";
}

window.addEventListener("click", (event) => {
  const modal = document.getElementById("modal");
  if (event.target === modal) {
    modal.style.display = "none";
  }
});

function showMenu(event) {
  const popup = document.getElementById("popupMenu");
  popup.style.display = "flex";
}

function hideMenu() {
  const popup = document.getElementById("popupMenu");
  popup.style.display = "none";
}

window.addEventListener("click", (event) => {
  const PopUpMenu = document.getElementById("popupMenu");
  if (!PopUpMenu.contains(event.target) && !event.target.closest('.regiicon') && !event.target.closest('.cancel')) {
    PopUpMenu.style.display = "none";
  }
});

function startCountdown() {
  const dealCards = document.querySelectorAll('.deal-card');

  dealCards.forEach(card => {
    const countdownEl = card.querySelector('.countdown');
    const progressBar = card.querySelector('.progress-bar');
    const endTime = new Date(card.dataset.endtime);
    const now = new Date();
    const totalDuration = endTime - now;

    function updateCountdown() {
      const currentTime = new Date();
      let diff = endTime - currentTime;

      if (diff <= 0) {
        countdownEl.textContent = "Deal expired!";
        progressBar.style.width = "0%";
        clearInterval(interval);
        return;
      }

      const hours = Math.floor(diff / (1000 * 60 * 60));
      const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
      const seconds = Math.floor((diff % (1000 * 60)) / 1000);
      countdownEl.textContent = `${hours}h ${minutes}m ${seconds}s`;

      const percentage = (diff / totalDuration) * 100;
      progressBar.style.width = `${percentage}%`;
    }

    updateCountdown();
    const interval = setInterval(updateCountdown, 1000);
  });
}

function updateScrollButtons() {
  const container = document.getElementById("dealsScroll");
  const leftBtn = document.querySelector(".scroll-btn.left");
  const rightBtn = document.querySelector(".scroll-btn.right");

  if (container.scrollLeft > 0) {
    leftBtn.style.display = "block";
  } else {
    leftBtn.style.display = "none";
  }

  if (container.scrollWidth - container.clientWidth - container.scrollLeft > 5) {
    rightBtn.style.display = "block";
  } else {
    rightBtn.style.display = "none";
  }
}

function scrollToLeft() {
  const container = document.getElementById("dealsScroll");
  container.scrollBy({ left: -300, behavior: "smooth" });
  setTimeout(updateScrollButtons, 400);
}

function scrollRight() {
  const container = document.getElementById("dealsScroll");
  container.scrollBy({ left: 300, behavior: "smooth" });
  setTimeout(updateScrollButtons, 400);
}

function gotocart() {
  if (!isAuthenticated) {
    showPopup("❌ Please log in to visit your cart", "error");
    setTimeout(() => openModal('login'), 0);
    return;
  } else {
    window.location.href = '/my-cart/';
  }
}

function gotoorderhistory() {
  if (!isAuthenticated) {
    showPopup("❌ Please log in to visit your Order History", "error");
    setTimeout(() => openModal('login'), 0);
    return;
  } else {
    window.location.href = '/my-order-history/';
  }
}

function gotolander() {
  window.location.href = '/';
}

function goToApplicationPage() {
  window.location.href = '/apply-for-shop/';
}

function gotoShopOrders() {
  window.location.href = '/my-shop-orders/';
}

function gotoShopMenu() {
  window.location.href = '/my-menu/';
}

function gotoRideDashboard() {
  window.location.href = '/available-orders/';
}

function editProfile() {
  window.location.href = '/profile/edit/';
}

function editShopInfo() {
  window.location.href = '/shop-profile/edit/';
}

function editRiderInfo() {
  window.location.href = '/rider-profile/edit/';
}

function addToCart(foodId, itemPrice, itemImage, quantity) {
  if (!isAuthenticated) {
    showPopup("❌ Please log in to add items to your cart", "error");
    setTimeout(() => openModal('login'), 0);
    return;
  }

  quantity = parseInt(quantity);
  if (quantity <= 0 || isNaN(quantity)) {
    Swal.fire({
      icon: "error",
      title: "Invalid Quantity",
      text: "⚠️ Please enter a valid quantity."
    });
    return;
  }

  fetch('/api/add-to-cart/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken'),
    },
    body: JSON.stringify({
      food_id: foodId,
      quantity: quantity
    }),
  })
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        showPopup("✅ Successfully Added To Cart");
      } else {
        showPopup("❌ failed To Add In Your Cart", "error");
      }
    })
    .catch(() => {
      Swal.fire({
        icon: "error",
        title: "Error",
        text: "❌ Something went wrong while adding to cart."
      });
    });
}

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}