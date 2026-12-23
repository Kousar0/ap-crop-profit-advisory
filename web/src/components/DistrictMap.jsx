import { useEffect, useRef } from 'react'
import L from 'leaflet'

export default function DistrictMap({ districts, selectedDistrict, onSelect }) {
  const mapRef = useRef(null)
  const instanceRef = useRef(null)

  useEffect(() => {
    if (!mapRef.current || instanceRef.current) return
    const map = L.map(mapRef.current).setView([15.9, 80.5], 6.4)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap',
    }).addTo(map)
    instanceRef.current = map
    return () => {
      map.remove()
      instanceRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = instanceRef.current
    if (!map || !districts.length) return

    const markers = []
    districts.forEach((d) => {
      const isSelected = d.district === selectedDistrict
      const marker = L.circleMarker([d.lat, d.lon], {
        radius: isSelected ? 10 : 6,
        color: isSelected ? '#15803d' : '#0284c7',
        fillColor: isSelected ? '#22c55e' : '#38bdf8',
        fillOpacity: 0.85,
        weight: 2,
      })
        .bindPopup(`<b>${d.district}</b><br/>Avg Kharif Rain: ${d.avg_rain_mm} mm`)
        .on('click', () => onSelect(d.district))
        .addTo(map)
      markers.push(marker)
      if (isSelected) {
        map.panTo([d.lat, d.lon])
      }
    })

    return () => {
      markers.forEach((m) => m.remove())
    }
  }, [districts, selectedDistrict, onSelect])

  return <div ref={mapRef} className="h-56 w-full rounded-xl border border-slate-200 z-0" />
}
