import { useEffect, useState } from 'react'
export function useRoute(){const read=()=>location.hash.slice(1)||'/';const [route,setRoute]=useState(read);useEffect(()=>{const on=()=>setRoute(read());addEventListener('hashchange',on);return()=>removeEventListener('hashchange',on)},[]);const navigate=path=>{location.hash=path};return[route,navigate]}
