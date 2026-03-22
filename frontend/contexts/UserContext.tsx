import React, { createContext, useContext, useState, useEffect } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Device from 'expo-device';

interface UserContextType {
  userId: string | null;
  isLoading: boolean;
}

const UserContext = createContext<UserContextType>({
  userId: null,
  isLoading: true,
});

export const useUser = () => useContext(UserContext);

export const UserProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [userId, setUserId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    initializeUser();
  }, []);

  const initializeUser = async () => {
    try {
      // Önce kayıtlı user ID var mı kontrol et
      let storedUserId = await AsyncStorage.getItem('user_id');

      if (!storedUserId) {
        // Yoksa yeni unique ID oluştur
        // Device ID + timestamp ile unique ID
        const deviceId = Device.modelId || Device.deviceName || 'unknown';
        const timestamp = Date.now();
        const randomStr = Math.random().toString(36).substring(7);
        storedUserId = `user_${deviceId}_${timestamp}_${randomStr}`;

        // Kaydet
        await AsyncStorage.setItem('user_id', storedUserId);
        console.log('✅ Yeni user ID oluşturuldu:', storedUserId);
      } else {
        console.log('✅ Mevcut user ID yüklendi:', storedUserId);
      }

      setUserId(storedUserId);
    } catch (error) {
      console.error('❌ User ID hatası:', error);
      // Fallback: random ID
      const fallbackId = `user_${Date.now()}_${Math.random().toString(36).substring(7)}`;
      setUserId(fallbackId);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <UserContext.Provider value={{ userId, isLoading }}>
      {children}
    </UserContext.Provider>
  );
};
