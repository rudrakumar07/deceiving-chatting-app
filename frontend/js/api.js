/**
 * Hey! This is our main API client. 
 * Use this for all network calls. It's smart enough to grab 
 * your session token automatically so you don't have to.
 */

const API = {
    /**
     * The engine room for our requests. 
     * Handles tokens, content types, and auto-logging out.
     */
    async _request(method, path, body = null) {
        // Grab the token from storage
        const token = sessionStorage.getItem("sessionToken");
        const headers = {};
        
        // If it's not a file upload, assume it's JSON
        if (!(body instanceof FormData)) {
            headers["Content-Type"] = "application/json";
        }
        
        // Plug in the token if we have one
        if (token) {
            headers["Authorization"] = "Bearer " + token;
        }

        const options = { method, headers };
        if (body) {
            // FormData is special, Fetch handles it differently than JSON
            options.body = body instanceof FormData ? body : JSON.stringify(body);
        }

        try {
            const response = await fetch(path, options);
            
            // If the server says we're unauthorized, kick the user out.
            // (But don't do it on the login page!)
            if (response.status === 401 && !path.includes("/auth/login")) {
                console.warn("Session's dead. Kicking to login...");
                this.logout();
            }
            
            return response;
        } catch (error) {
            console.error(`Something went wrong calling ${path}:`, error);
            throw error;
        }
    },

    // Standard wrappers for HTTP methods
    async get(path) { return this._request("GET", path); },
    async post(path, body) { return this._request("POST", path, body); },
    async put(path, body) { return this._request("PUT", path, body); },
    async delete(path) { return this._request("DELETE", path); },

    /**
     * Wipe everything and go home.
     */
    logout() {
        sessionStorage.removeItem("sessionToken");
        window.location.href = "index.html";
    }
};

// Security feature: Logout on manual page refresh
if (performance.getEntriesByType("navigation")[0]?.type === "reload") {
    console.log("Page refresh detected. Logging out...");
    API.logout();
}
