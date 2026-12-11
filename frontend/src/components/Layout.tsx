import { Outlet, useLocation } from 'react-router'
import Header from './Header.tsx'

//Два фрейма: шапка и тело
export default function Layout() {
  const { pathname } = useLocation()
  return (
    <>
      <Header />
      {/* key сбрасывает состояние страницы при переходе, например между чужим и своим инвентарём */}
      <main key={pathname}>
        <Outlet />
      </main>
    </>
  )
}
