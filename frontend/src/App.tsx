import { Route, Routes } from 'react-router'
import Layout from './components/Layout.tsx'
import CatalogPage from './pages/CatalogPage.tsx'
import HistoryPage from './pages/HistoryPage.tsx'
import HomePage from './pages/HomePage.tsx'
import InventoryPage from './pages/InventoryPage.tsx'
import ItemFormPage from './pages/ItemFormPage.tsx'
import LoginPage from './pages/LoginPage.tsx'
import LogoutPage from './pages/LogoutPage.tsx'
import ProfilePage from './pages/ProfilePage.tsx'
import RegisterPage from './pages/RegisterPage.tsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="catalog" element={<CatalogPage />} />
        <Route path="catalog/add" element={<ItemFormPage />} />
        <Route path="catalog/edit/:itemId" element={<ItemFormPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="logout" element={<LogoutPage />} />
        <Route path="profile/:userId" element={<ProfilePage />} />
        <Route path="profile/:userId/inventory" element={<InventoryPage />} />
        <Route path="profile/:userId/history" element={<HistoryPage />} />
        <Route path="*" element={<p>Страница не найдена</p>} />
      </Route>
    </Routes>
  )
}
