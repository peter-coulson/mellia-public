import type { ReactNode } from 'react'
import { useParams } from 'react-router-dom'

export default function CardDetailPage(): ReactNode {
  const { id } = useParams<{ id: string }>()

  return (
    <div>
      <h1>Card Detail</h1>
      <p>Card detail page placeholder for card: {id}</p>
    </div>
  )
}
