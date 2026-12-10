document.addEventListener("DOMContentLoaded", () => {
	document.querySelectorAll("[data-password-toggle]").forEach((button) => {
		button.addEventListener("click", () => {
			const input = document.getElementById(button.getAttribute("aria-controls"));
			if (!input) return;

			const showPassword = input.type === "password";
			input.type = showPassword ? "text" : "password";
			button.setAttribute("aria-pressed", String(showPassword));
			button.setAttribute("aria-label", showPassword ? "Hide password" : "Show password");
			button.innerHTML = showPassword
				? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 3 18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.2A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a16 16 0 0 1-3.1 3.8M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10 10 0 0 0 4-.8"/></svg>'
				: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';
		});
	});

	const passwordInput = document.querySelector("[data-strong-password]");
	const confirmInput = document.querySelector("[data-confirm-password]");
	const credentialForm = document.getElementById("credential-reset-form");
	const passwordRuleChecks = {
		length: (value) => value.length >= 8,
		upper: (value) => /[A-Z]/.test(value),
		lower: (value) => /[a-z]/.test(value),
		number: (value) => /[0-9]/.test(value),
		special: (value) => /[^A-Za-z0-9]/.test(value)
	};

	const validateStrongPassword = () => {
		if (!passwordInput) return true;
		const value = passwordInput.value;
		const unmetRules = [];
		Object.entries(passwordRuleChecks).forEach(([rule, check]) => {
			const satisfied = check(value);
			const indicator = document.querySelector(`[data-password-rule="${rule}"]`);
			if (indicator) {
				indicator.classList.toggle("is-satisfied", satisfied);
				indicator.setAttribute("aria-checked", String(satisfied));
			}
			if (!satisfied) unmetRules.push(rule);
		});
		passwordInput.setCustomValidity(unmetRules.length
			? "Meet all listed password requirements before saving."
			: "");
		validatePasswordConfirmation();
		return unmetRules.length === 0;
	};

	const validatePasswordConfirmation = () => {
		if (!confirmInput) return true;
		const original = document.getElementById(confirmInput.dataset.confirmPassword);
		const matches = original && confirmInput.value === original.value;
		confirmInput.setCustomValidity(matches ? "" : "Passwords do not match.");
		return Boolean(matches);
	};

	if (passwordInput) passwordInput.addEventListener("input", validateStrongPassword);
	if (confirmInput) confirmInput.addEventListener("input", validatePasswordConfirmation);
	if (credentialForm) {
		credentialForm.addEventListener("submit", (event) => {
			const isValid = validateStrongPassword() && validatePasswordConfirmation();
			if (!isValid) {
				event.preventDefault();
				credentialForm.reportValidity();
			}
		});
	}

	document.querySelectorAll("[data-gmail-input]").forEach((input) => {
		const validate = () => {
			const value = input.value.trim();
			const valid = !value || /^[A-Z0-9][A-Z0-9._%+-]*@gmail\.com$/i.test(value);
			input.setCustomValidity(valid ? "" : "Enter a valid Gmail address ending in @gmail.com.");
		};
		input.addEventListener("input", validate);
		input.addEventListener("blur", validate);
	});

	document.querySelectorAll("[data-phone-input]").forEach((input) => {
		const validate = () => {
			input.value = input.value.replace(/\D/g, "").slice(0, 10);
			const valid = /^[0-9]{10}$/.test(input.value);
			input.setCustomValidity(valid ? "" : "Enter exactly 10 digits after the +91 country code.");
		};
		input.addEventListener("input", validate);
		input.addEventListener("blur", validate);
	});

	const form = document.getElementById("attendance-location-form");
	if (!form) return;

	const latitude = document.getElementById("latitude");
	const longitude = document.getElementById("longitude");
	const status = document.getElementById("location-status");
	const detectButton = document.getElementById("detect-location");
	const confirmButton = document.getElementById("confirm-location");
	const locationMethod = document.getElementById("location-method");
	const locationConfirmed = document.getElementById("location-confirmed");
	const map = document.getElementById("location-map");
	const mapPlaceholder = document.getElementById("map-placeholder");
	const submitButtons = form.querySelectorAll('button[type="submit"]');
	let leafletMap = null;
	let marker = null;
	let selectedMethod = "";

	const coordinatesAreValid = () => {
		const lat = Number(latitude.value);
		const lon = Number(longitude.value);
		const valid = latitude.value !== "" && longitude.value !== ""
			&& Number.isFinite(lat) && Number.isFinite(lon)
			&& lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180;

		latitude.setCustomValidity(valid || latitude.value === ""
			? "" : "Latitude must be between -90 and 90.");
		longitude.setCustomValidity(valid || longitude.value === ""
			? "" : "Longitude must be between -180 and 180.");
		return valid;
	};

	const updateMap = (method, pan = true, formatCoordinates = true) => {
		const valid = coordinatesAreValid();
		locationConfirmed.value = "0";
		submitButtons.forEach((button) => { button.disabled = true; });
		confirmButton.disabled = !valid;

		if (!valid) {
			locationMethod.value = "";
			selectedMethod = "";
			return false;
		}

		const lat = Number(latitude.value);
		const lon = Number(longitude.value);
		if (formatCoordinates) {
			latitude.value = lat.toFixed(7);
			longitude.value = lon.toFixed(7);
		}
		selectedMethod = method;
		locationMethod.value = method;
		if (leafletMap && window.L) {
			if (!marker) {
				marker = L.marker([lat, lon], { draggable: true }).addTo(leafletMap);
				marker.on("dragend", () => {
					const point = marker.getLatLng();
					latitude.value = point.lat.toFixed(7);
					longitude.value = point.lng.toFixed(7);
					updateMap("manual", false);
				});
			} else {
				marker.setLatLng([lat, lon]);
			}
			if (pan) leafletMap.setView([lat, lon], Math.max(leafletMap.getZoom(), 15));
		}
		status.textContent = `Selected coordinates: ${latitude.value}, ${longitude.value}. ${
			method === "gps" ? "Location detected by your browser; not independently verified." : "Manually selected."
		} Confirm this location before checking in or out.`;
		status.dataset.state = "selected";
		return true;
	};

	if (window.L) {
		leafletMap = L.map(map, { scrollWheelZoom: true }).setView([20.5937, 78.9629], 5);
		L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
			maxZoom: 19,
			attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
		}).addTo(leafletMap);
		mapPlaceholder.hidden = true;
		leafletMap.on("click", (event) => {
			latitude.value = event.latlng.lat.toFixed(7);
			longitude.value = event.latlng.lng.toFixed(7);
			updateMap("manual", false);
		});
	} else {
		mapPlaceholder.textContent = "The interactive map could not load. You can still enter coordinates below and confirm them.";
	}

	[latitude, longitude].forEach((input) => {
		input.addEventListener("input", () => {
			if (latitude.value && longitude.value) updateMap("manual", false, false);
			else {
				coordinatesAreValid();
				locationConfirmed.value = "0";
				submitButtons.forEach((button) => { button.disabled = true; });
				confirmButton.disabled = true;
			}
		});
	});

	confirmButton.addEventListener("click", () => {
		if (!coordinatesAreValid() || !selectedMethod) return;
		locationConfirmed.value = "1";
		submitButtons.forEach((button) => { button.disabled = false; });
		status.textContent = `Location confirmed: ${latitude.value}, ${longitude.value}. ${
			selectedMethod === "gps" ? "GPS detected by browser (not independently verified)." : "Manually selected."
		}`;
		status.dataset.state = "success";
	});

	detectButton.addEventListener("click", () => {
		locationConfirmed.value = "0";
		submitButtons.forEach((button) => { button.disabled = true; });
		if (!navigator.geolocation) {
			status.textContent = "Location services are unavailable in this browser. Select a point on the map or enter coordinates manually.";
			status.dataset.state = "error";
			return;
		}

		detectButton.disabled = true;
		status.textContent = "Waiting for location permission and a GPS fix...";
		status.dataset.state = "loading";

		navigator.geolocation.getCurrentPosition((position) => {
			latitude.value = position.coords.latitude.toFixed(6);
			longitude.value = position.coords.longitude.toFixed(6);
			updateMap("gps");
			const accuracy = Math.round(position.coords.accuracy);
			status.textContent = `Location detected by browser: ${latitude.value}, ${longitude.value} (reported accuracy about ${accuracy} m). Confirm this location before checking in or out.`;
			status.dataset.state = "selected";
			detectButton.disabled = false;
		}, (error) => {
			const messages = {
				1: "Location permission was denied. Allow location access in your browser or enter coordinates manually.",
				2: "Your location could not be determined. Check GPS availability or enter coordinates manually.",
				3: "Location detection timed out. Try again or enter coordinates manually."
			};
			status.textContent = messages[error.code] || "Location detection failed. Enter coordinates manually.";
			status.dataset.state = "error";
			detectButton.disabled = false;
		}, { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 });
	});

	form.addEventListener("submit", (event) => {
		if (!coordinatesAreValid() || locationConfirmed.value !== "1" || !selectedMethod) {
			event.preventDefault();
			status.textContent = "Select a valid location and choose Confirm Location before checking in or out.";
			status.dataset.state = "error";
			if (!coordinatesAreValid()) latitude.reportValidity();
		}
	});
});
