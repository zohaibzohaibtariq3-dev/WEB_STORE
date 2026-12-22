const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

export async function getProducts() {
  const response = await fetch(`${API_BASE_URL}/products?page=1&page_size=20`)
  const data = await response.json()
  if (!response.ok) throw new Error(JSON.stringify(data))
  return (data.items || []).map(p => ({
    id: p.id,
    name: p.name,
    image: p.primary_image_url,
    rating: Number(p.average_rating || 0),
    price: Number(p.final_price ?? p.price),
  }))
}

export async function getProductById(id) {
  const response = await fetch(`${API_BASE_URL}/products/${id}`)
  const data = await response.json()
  if (!response.ok) throw new Error(JSON.stringify(data))
  return data
}
