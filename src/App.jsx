import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, ProtectedRoute } from './context/AuthContext'
import { CartProvider } from './context/CartContext'
import { ToastProvider } from './context/ToastContext'
import { WishlistProvider } from './context/WishlistContext'

import BrandsPage from './pages/BrandsPage'
import CartPage from './pages/CartPage'
import CategoryPage from './pages/CategoryPage'
import CheckEmailPage from './pages/CheckEmailPage'
import CheckoutPage from './pages/CheckoutPage'
import CreateAccountPage from './pages/CreateAccountPage'
import EmailVerifyPage from './pages/EmailVerifyPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import HomePage from './pages/HomePage'
import LegalPage from './pages/LegalPage'
import LoginPage from './pages/LoginPage'
import NewArrivalsPage from './pages/NewArrivalsPage'
import OrdersListPage from './pages/OrdersListPage'
import OrdersPage from './pages/OrdersPage'
import PasswordResetSuccessPage from './pages/PasswordResetSuccessPage'
import PaymentMethodsPage from './pages/PaymentMethodsPage'
import ProductDetailPage from './pages/ProductDetailPage'
import ProfilePage from './pages/ProfilePage'
import ProfilePlaceholderPage from './pages/ProfilePlaceholderPage'
import ReturnDetailsPage from './pages/ReturnDetailsPage'
import ReturnPackagePage from './pages/ReturnPackagePage'
import ReturnPhotosPage from './pages/ReturnPhotosPage'
import ReturnRequestPage from './pages/ReturnRequestPage'
import ReturnServicePage from './pages/ReturnServicePage'
import SetNewPasswordPage from './pages/SetNewPasswordPage'
import SetupProfilePage from './pages/SetupProfilePage'
import SuccessPage from './pages/SuccessPage'
import TransactionHistoryPage from './pages/TransactionHistoryPage'
import VerificationPage from './pages/VerificationPage'
import WishlistPage from './pages/WishlistPage'

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <CartProvider>
            <WishlistProvider>
              <Routes>
                {/* Public storefront */}
                <Route path="/" element={<HomePage />} />
                <Route path="/home" element={<HomePage />} />
                <Route path="/product" element={<ProductDetailPage />} />
                <Route path="/product/:id" element={<ProductDetailPage />} />
                <Route path="/category" element={<CategoryPage />} />
                <Route path="/category/:slug" element={<CategoryPage />} />
                <Route path="/shop" element={<CategoryPage />} />
                <Route path="/brands" element={<BrandsPage />} />
                <Route path="/new-arrivals" element={<NewArrivalsPage />} />
                <Route path="/cart" element={<CartPage />} />
                <Route path="/wishlist" element={<WishlistPage />} />
                <Route path="/legal/:slug" element={<LegalPage />} />
                <Route path="/about" element={<LegalPage slugOverride="about" />} />
                <Route path="/faq" element={<LegalPage slugOverride="faq" />} />
                <Route path="/privacy" element={<LegalPage slugOverride="privacy-policy" />} />
                <Route path="/terms" element={<LegalPage slugOverride="terms-and-conditions" />} />

                {/* Authentication */}
                <Route path="/login" element={<LoginPage />} />
                <Route path="/signup" element={<CreateAccountPage />} />
                <Route path="/create-account" element={<CreateAccountPage />} />
                <Route path="/verify-email" element={<EmailVerifyPage />} />
                <Route path="/email-verify" element={<EmailVerifyPage />} />
                <Route path="/verification" element={<VerificationPage />} />
                <Route path="/setup-profile" element={<SetupProfilePage />} />
                <Route path="/success" element={<SuccessPage />} />
                <Route path="/account-created" element={<SuccessPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/forgot-password/check-email" element={<CheckEmailPage />} />
                <Route path="/check-email" element={<CheckEmailPage />} />
                <Route path="/forgot-password/set-password" element={<SetNewPasswordPage />} />
                <Route path="/reset-password" element={<SetNewPasswordPage />} />
                <Route path="/forgot-password/success" element={<PasswordResetSuccessPage />} />
                <Route path="/password-reset-success" element={<PasswordResetSuccessPage />} />

                {/* Protected checkout & customer account */}
                <Route path="/checkout" element={<ProtectedRoute><CheckoutPage /></ProtectedRoute>} />
                <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
                <Route path="/profile/orders" element={<ProtectedRoute><OrdersListPage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId" element={<ProtectedRoute><OrdersPage /></ProtectedRoute>} />
                <Route path="/orders" element={<ProtectedRoute><OrdersListPage /></ProtectedRoute>} />
                <Route path="/orders/:orderId" element={<ProtectedRoute><OrdersPage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId/return" element={<ProtectedRoute><ReturnRequestPage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId/return/details" element={<ProtectedRoute><ReturnDetailsPage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId/return/photos" element={<ProtectedRoute><ReturnPhotosPage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId/return/service" element={<ProtectedRoute><ReturnServicePage /></ProtectedRoute>} />
                <Route path="/profile/orders/:orderId/return/package" element={<ProtectedRoute><ReturnPackagePage /></ProtectedRoute>} />
                <Route path="/profile/payment-methods" element={<ProtectedRoute><PaymentMethodsPage /></ProtectedRoute>} />
                <Route path="/profile/payment-methods/transactions" element={<ProtectedRoute><TransactionHistoryPage /></ProtectedRoute>} />
                <Route path="/profile/placeholder" element={<ProtectedRoute><ProfilePlaceholderPage /></ProtectedRoute>} />

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </WishlistProvider>
          </CartProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
