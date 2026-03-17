import React, { useEffect, useRef } from 'react';
import { View, Text, StyleSheet, Animated, Easing } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

export default function AnimatedSplash({ onFinish }: { onFinish: () => void }) {
  const fadeAnim = useRef(new Animated.Value(0)).current;
  const scaleAnim = useRef(new Animated.Value(0.5)).current;
  const steamAnim1 = useRef(new Animated.Value(0)).current;
  const steamAnim2 = useRef(new Animated.Value(0)).current;
  const steamAnim3 = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    // Ana animasyon sekansı
    Animated.sequence([
      // Fincan belirir
      Animated.parallel([
        Animated.timing(fadeAnim, {
          toValue: 1,
          duration: 800,
          useNativeDriver: true,
        }),
        Animated.spring(scaleAnim, {
          toValue: 1,
          friction: 4,
          tension: 40,
          useNativeDriver: true,
        }),
      ]),
      // Buhar animasyonları başlar
      Animated.parallel([
        Animated.loop(
          Animated.sequence([
            Animated.timing(steamAnim1, {
              toValue: 1,
              duration: 1500,
              easing: Easing.ease,
              useNativeDriver: true,
            }),
            Animated.timing(steamAnim1, {
              toValue: 0,
              duration: 0,
              useNativeDriver: true,
            }),
          ])
        ),
        Animated.loop(
          Animated.sequence([
            Animated.delay(300),
            Animated.timing(steamAnim2, {
              toValue: 1,
              duration: 1500,
              easing: Easing.ease,
              useNativeDriver: true,
            }),
            Animated.timing(steamAnim2, {
              toValue: 0,
              duration: 0,
              useNativeDriver: true,
            }),
          ])
        ),
        Animated.loop(
          Animated.sequence([
            Animated.delay(600),
            Animated.timing(steamAnim3, {
              toValue: 1,
              duration: 1500,
              easing: Easing.ease,
              useNativeDriver: true,
            }),
            Animated.timing(steamAnim3, {
              toValue: 0,
              duration: 0,
              useNativeDriver: true,
            }),
          ])
        ),
      ]),
    ]).start();

    // 2.5 saniye sonra splash'i kapat
    const timer = setTimeout(() => {
      Animated.timing(fadeAnim, {
        toValue: 0,
        duration: 500,
        useNativeDriver: true,
      }).start(() => {
        onFinish();
      });
    }, 2500);

    return () => clearTimeout(timer);
  }, []);

  const steam1Translate = steamAnim1.interpolate({
    inputRange: [0, 1],
    outputRange: [0, -50],
  });

  const steam2Translate = steamAnim2.interpolate({
    inputRange: [0, 1],
    outputRange: [0, -50],
  });

  const steam3Translate = steamAnim3.interpolate({
    inputRange: [0, 1],
    outputRange: [0, -50],
  });

  const steam1Opacity = steamAnim1.interpolate({
    inputRange: [0, 0.5, 1],
    outputRange: [0, 1, 0],
  });

  const steam2Opacity = steamAnim2.interpolate({
    inputRange: [0, 0.5, 1],
    outputRange: [0, 1, 0],
  });

  const steam3Opacity = steamAnim3.interpolate({
    inputRange: [0, 0.5, 1],
    outputRange: [0, 1, 0],
  });

  return (
    <View style={styles.container}>
      <Animated.View
        style={{
          opacity: fadeAnim,
          transform: [{ scale: scaleAnim }],
          alignItems: 'center',
        }}
      >
        {/* Buhar animasyonları */}
        <View style={styles.steamContainer}>
          <Animated.View
            style={[
              styles.steam,
              {
                left: -30,
                opacity: steam1Opacity,
                transform: [{ translateY: steam1Translate }],
              },
            ]}
          >
            <Ionicons name="ellipse" size={20} color="#8B4513" />
          </Animated.View>
          <Animated.View
            style={[
              styles.steam,
              {
                left: 0,
                opacity: steam2Opacity,
                transform: [{ translateY: steam2Translate }],
              },
            ]}
          >
            <Ionicons name="ellipse" size={20} color="#8B4513" />
          </Animated.View>
          <Animated.View
            style={[
              styles.steam,
              {
                left: 30,
                opacity: steam3Opacity,
                transform: [{ translateY: steam3Translate }],
              },
            ]}
          >
            <Ionicons name="ellipse" size={20} color="#8B4513" />
          </Animated.View>
        </View>

        {/* Fincan ikonu */}
        <Ionicons name="cafe" size={120} color="#8B4513" />

        {/* Uygulama adı */}
        <Text style={styles.appName}>Kahve Falı AI</Text>
        <Text style={styles.tagline}>Fincanınızdaki sırları keşfedin</Text>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F1E8',
    justifyContent: 'center',
    alignItems: 'center',
  },
  steamContainer: {
    height: 60,
    width: 100,
    position: 'relative',
    marginBottom: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
  steam: {
    position: 'absolute',
    bottom: 0,
  },
  appName: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#8B4513',
    marginTop: 20,
  },
  tagline: {
    fontSize: 16,
    color: '#666',
    marginTop: 8,
  },
});
