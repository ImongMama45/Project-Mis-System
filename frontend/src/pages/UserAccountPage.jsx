import { useState, useEffect } from 'react';
import { Calendar, ChevronLeft, ChevronRight, User, Mail, Phone, Briefcase, Lock, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import Header from '../components/Header';
import Footer from '../components/Footer.jsx';
import api from '../api/axios';

export default function UserAccountSettingsDashboard() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isEditing, setIsEditing] = useState(false);
  const [showPasswordModal, setShowPasswordModal] = useState(false);
  const [passwordData, setPasswordData] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
  const [passwordError, setPasswordError] = useState('');
  const [passwordLoading, setPasswordLoading] = useState(false);
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    email: '',
    contact_number: '',
    specialization: ''
  });
  
  // Calendar data for November 2022
  const calendarDays = [
    { day: null }, { day: 1 }, { day: 2 }, { day: 3 }, { day: 4 }, { day: 5 }, { day: 6 },
    { day: 7 }, { day: 8 }, { day: 9 }, { day: 10 }, { day: 11 }, { day: 12 }, { day: 13 },
    { day: 14 }, { day: 15 }, { day: 16 }, { day: 17 }, { day: 18 }, { day: 19 }, { day: 20 },
    { day: 21 }, { day: 22 }, { day: 23 }, { day: 24 }, { day: 25 }, { day: 26 }, { day: 27 },
    { day: 28 }, { day: 29 }, { day: 30 }
  ];
  
  const highlightedDays = [];
  
  const schedules = [
  ];

  // Fetch user profile on component mount
  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      
      if (!token) {
        setError('Not authenticated. Please login.');
        setLoading(false);
        return;
      }

      const response = await api.get('/accounts/profile/');
      const data = response.data;
      setProfile(data);
      
      // Initialize form data
      setFormData({
        first_name: data.first_name || '',
        last_name: data.last_name || '',
        email: data.email || '',
        contact_number: data.staff_profile?.contact_number || '',
      });
      
      setError(null);
    } catch (err) {
      setError(err.message);
      console.error('Error fetching profile:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleUpdateProfile = async () => {
    try {
      const token = localStorage.getItem('access_token');
      
      if (!token) {
        setError('Not authenticated. Please login.');
        return;
      }

      // Get staff profile ID from the current profile
      const staffProfileId = profile.staff_profile?.id || profile.id;

      await api.put(`/accounts/staff-management/${staffProfileId}/`, {
        username: profile.username,
        first_name: formData.first_name,
        last_name: formData.last_name,
        email: formData.email,
        contact_number: formData.contact_number,
        role: profile.role || profile.staff_profile?.role
      });
      
      // Refresh profile data
      await fetchProfile();
      
      setIsEditing(false);
      alert('Profile updated successfully!');
    } catch (err) {
      setError(err.message);
      console.error('Error updating profile:', err);
      alert('Failed to update profile: ' + err.message);
    }
  };

  const handleChangePassword = async () => {
    setPasswordError('');
    if (!passwordData.current_password || !passwordData.new_password || !passwordData.confirm_password) {
      setPasswordError('All fields are required');
      return;
    }
    if (passwordData.new_password.length < 8) {
      setPasswordError('New password must be at least 8 characters long');
      return;
    }
    if (passwordData.new_password !== passwordData.confirm_password) {
      setPasswordError('New passwords do not match');
      return;
    }
    try {
      setPasswordLoading(true);
      await api.post('/accounts/change-password/', {
        old_password: passwordData.current_password,
        new_password: passwordData.new_password,
        new_password_confirm: passwordData.confirm_password
      });
      alert('Password changed successfully!');
      setShowPasswordModal(false);
      setPasswordData({ current_password: '', new_password: '', confirm_password: '' });
    } catch (err) {
      setPasswordError(err.response?.data?.error || 'Failed to change password.');
    } finally {
      setPasswordLoading(false);
    }
  };

  const getRoleDisplay = (role) => {
    const roleMap = {
      'admin': 'Administrator',
      'staff': 'Maintenance Staff',
      'user': 'User',
      'Maintenance Staff': 'Maintenance Staff'
    };
    return roleMap[role] || role;
  };

  const getRoleBadgeColor = (role) => {
    const colorMap = {
      'admin': 'bg-purple-100 text-purple-800 border-purple-300',
      'staff': 'bg-blue-100 text-blue-800 border-blue-300',
      'user': 'bg-gray-100 text-gray-800 border-gray-300',
      'Maintenance Staff': 'bg-blue-100 text-blue-800 border-blue-300'
    };
    return colorMap[role] || 'bg-gray-100 text-gray-800 border-gray-300';
  };

  if (loading) {
    return (
      <div className="flex min-h-screen bg-gray-100 items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-slate-800 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading profile...</p>
        </div>
      </div>
    );
  }

  if (error && !profile) {
    return (
      <div className="flex min-h-screen bg-gray-100 items-center justify-center">
        <div className="bg-white p-8 rounded-lg shadow-lg text-center">
          <p className="text-red-600 font-semibold mb-4">Error: {error}</p>
          <button 
            onClick={fetchProfile}
            className="px-6 py-2 bg-slate-800 text-white rounded hover:bg-slate-700"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
    <Header />
    <div className="flex min-h-screen bg-gray-100">
      {/* Main Content */}
      <div className="flex-1 p-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Account Settings</h1>
          <p className="text-gray-600 mt-1">Manage your profile and account preferences</p>
        </div>

        <div className="grid grid-cols-3 gap-6">
          {/* Left Column - Stats and Form */}
          <div className="col-span-2 space-y-6">
            {/* Stats Cards */}
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-slate-800 text-white p-6 rounded-lg text-center">
                <p className="text-sm mb-2">Number of Pendings (Month)</p>
                <p className="text-5xl font-bold">5</p>
              </div>
            </div>

            {/* Profile Form */}
            <div className="bg-white p-6 rounded-lg shadow">
              {/* Role Badge */}
              <div className="mb-6 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <User className="text-slate-600" size={24} />
                  <h2 className="text-xl font-bold text-slate-900">Profile Information</h2>
                </div>
                <div className={`px-4 py-2 rounded-full border-2 flex items-center gap-2 ${getRoleBadgeColor(profile?.role || profile?.staff_profile?.role)}`}>
                  <Briefcase size={16} />
                  <span className="font-semibold text-sm">
                    Role: {getRoleDisplay(profile?.role || profile?.staff_profile?.role)}
                  </span>
                </div>
              </div>

              {/* Username (Read-only) */}
              <div className="mb-4">
                <label className="block text-sm font-semibold mb-2 text-gray-700">Username</label>
                <input
                  type="text"
                  value={profile?.username || ''}
                  disabled
                  className="w-full px-4 py-2 border border-gray-300 rounded bg-gray-100 text-gray-600 cursor-not-allowed"
                />
              </div>

              {/* Full Name */}
              <div className="grid grid-cols-2 gap-4 mb-4">
                <div>
                  <label className="block text-sm font-semibold mb-2 text-gray-700">First Name</label>
                  <input
                    type="text"
                    name="first_name"
                    value={formData.first_name}
                    onChange={handleInputChange}
                    disabled={!isEditing}
                    className={`w-full px-4 py-2 border border-gray-300 rounded ${isEditing ? 'bg-white' : 'bg-gray-50'}`}
                    placeholder="First Name"
                  />
                </div>
                <div>
                  <label className="block text-sm font-semibold mb-2 text-gray-700">Last Name</label>
                  <input
                    type="text"
                    name="last_name"
                    value={formData.last_name}
                    onChange={handleInputChange}
                    disabled={!isEditing}
                    className={`w-full px-4 py-2 border border-gray-300 rounded ${isEditing ? 'bg-white' : 'bg-gray-50'}`}
                    placeholder="Last Name"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 mb-4">
                <div>
                  <label className="block text-sm font-semibold mb-2 text-gray-700 flex items-center gap-2">
                    <Mail size={16} />
                    Email
                  </label>
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleInputChange}
                    disabled={!isEditing}
                    className={`w-full px-4 py-2 border border-gray-300 rounded ${isEditing ? 'bg-white' : 'bg-gray-50'}`}
                    placeholder="Email"
                  />
                </div>
                <div>
                  <label className="block text-sm font-semibold mb-2 text-gray-700 flex items-center gap-2">
                    <Phone size={16} />
                    Contact Number
                  </label>
                  <input
                    type="text"
                    name="contact_number"
                    value={formData.contact_number}
                    onChange={handleInputChange}
                    disabled={!isEditing}
                    className={`w-full px-4 py-2 border border-gray-300 rounded ${isEditing ? 'bg-white' : 'bg-gray-50'}`}
                    placeholder="Contact Number"
                  />
                </div>
              </div>


              {/* Action Buttons */}
              <div className="flex gap-4">
                {!isEditing ? (
                  <>
                    <button 
                      onClick={() => setIsEditing(true)}
                      className="px-6 py-2 bg-slate-800 text-white rounded hover:bg-slate-700 transition-colors"
                    >
                      EDIT PROFILE
                    </button>
                    <button
                      onClick={() => setShowPasswordModal(true)}
                      className="px-6 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 transition-colors flex items-center gap-2"
                    >
                      <Lock size={16} />
                      CHANGE PASSWORD
                    </button>
                  </>
                ) : (
                  <>
                    <button 
                      onClick={handleUpdateProfile}
                      className="px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700 transition-colors"
                    >
                      SAVE CHANGES
                    </button>
                    <button 
                      onClick={() => {
                        setIsEditing(false);
                        setFormData({
                          first_name: profile.first_name || '',
                          last_name: profile.last_name || '',
                          email: profile.email || '',
                          contact_number: profile.staff_profile?.contact_number || '',
                          specialization: profile.staff_profile?.specialization || ''
                        });
                      }}
                      className="px-6 py-2 bg-gray-500 text-white rounded hover:bg-gray-600 transition-colors"
                    >
                      CANCEL
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Right Column - Calendar and Schedules */}
          <div className="space-y-6">
            {/* Calendar */}
            <div className="bg-white p-6 rounded-lg shadow">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold">Track Complaint</h3>
              </div>

              <div className="flex items-center justify-between mb-4">
                <button className="p-1 hover:bg-gray-100 rounded">
                  <ChevronLeft size={20} />
                </button>
                <span className="font-medium">November, 2022</span>
                <button className="p-1 hover:bg-gray-100 rounded">
                  <ChevronRight size={20} />
                </button>
              </div>

              {/* Calendar Grid */}
              <div className="grid grid-cols-7 gap-1 text-center text-sm mb-2">
                {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((day, i) => (
                  <div key={i} className="font-semibold text-gray-600 py-1">
                    {day}
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-7 gap-1 text-center text-sm">
                {calendarDays.map((item, index) => (
                  <div
                    key={index}
                    className={`py-2 rounded ${
                      item.day === null
                        ? 'text-transparent'
                        : highlightedDays.includes(item.day)
                        ? 'bg-indigo-500 text-white'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`}
                  >
                    {item.day || '.'}
                  </div>
                ))}
              </div>

              <div className="mt-4 text-center">
                <button className="text-sm text-indigo-600 hover:underline">
                 <Link
                    to="/calendar"
                    className="text-blue-500 hover:text-blue-600 font-medium"
                    >
                    View Schedule →
                 </Link>
                </button>
              </div>
            </div>

            {/* Schedules */}
            <div className="space-y-3">
              {schedules.map((schedule, index) => (
                <div
                  key={index}
                  className="bg-white p-4 rounded-lg shadow flex items-center justify-between"
                >
                  <div>
                    <p className="font-semibold text-sm">{schedule.building}</p>
                    <p className="text-gray-600 text-xs">{schedule.room}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs font-semibold">{schedule.date}</p>
                    <p className="text-2xl font-bold">{schedule.day}</p>
                  </div>
                </div>
              ))}
            </div>

            {/* Contact Maintenance */}
            <div className="bg-gradient-to-br from-purple-100 to-pink-100 p-6 rounded-lg shadow text-center">
              <div className="mb-3">
                <div className="w-32 h-24 mx-auto bg-white rounded flex items-center justify-center">
                  <Briefcase size={48} className="text-purple-600" />
                </div>
              </div>
              <p className="font-semibold text-slate-900">Contact Maintenance</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    {showPasswordModal && (
      <div
        className="fixed inset-0 bg-black bg-opacity-50 flex justify-center items-center z-50 p-4"
        onClick={() => setShowPasswordModal(false)}
      >
        <div
          className="bg-white rounded-2xl w-full max-w-md p-8 shadow-2xl"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-2xl font-bold text-gray-800">Change Password</h3>
            <button onClick={() => setShowPasswordModal(false)} className="text-gray-400 hover:text-gray-600">
              <X size={24} />
            </button>
          </div>
          {passwordError && (
            <div className="mb-4 bg-red-50 text-red-600 p-3 rounded-lg border border-red-200 text-sm">
              {passwordError}
            </div>
          )}
          <div className="space-y-4">
            <input
              type="password"
              placeholder="Current Password"
              value={passwordData.current_password}
              onChange={(e) => setPasswordData({ ...passwordData, current_password: e.target.value })}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg"
            />
            <input
              type="password"
              placeholder="New Password (min 8 chars)"
              value={passwordData.new_password}
              onChange={(e) => setPasswordData({ ...passwordData, new_password: e.target.value })}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg"
            />
            <input
              type="password"
              placeholder="Confirm New Password"
              value={passwordData.confirm_password}
              onChange={(e) => setPasswordData({ ...passwordData, confirm_password: e.target.value })}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg"
            />
            <div className="flex gap-3 pt-2">
              <button
                onClick={handleChangePassword}
                disabled={passwordLoading}
                className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white py-3 rounded-lg font-semibold"
              >
                {passwordLoading ? 'Changing...' : 'Change Password'}
              </button>
              <button
                onClick={() => setShowPasswordModal(false)}
                className="flex-1 bg-gray-500 hover:bg-gray-600 text-white py-3 rounded-lg font-semibold"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      </div>
    )}
    <Footer />
    </>
  );
}