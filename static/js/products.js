function filterProducts() {

    const searchInput =
        document.getElementById("searchInput").value.toLowerCase();

    const category =
        document.getElementById("categoryFilter").value.toLowerCase();

    const products =
        document.querySelectorAll(".product-card");


    products.forEach(product => {

        const title =
            product.dataset.title;

        const productCategory =
            product.dataset.category;


        const matchesSearch =
            title.includes(searchInput);

        const matchesCategory =
            category === "all" ||
            productCategory === category;


        if (matchesSearch && matchesCategory) {
            product.style.display = "block";
        } else {
            product.style.display = "none";
        }

    });
}