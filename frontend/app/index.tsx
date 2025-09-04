import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Alert,
  Platform,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';

// Types
interface GameState {
  playerId: string;
  money: number;
  reputation: number;
  totalContracts: number;
  completedContracts: number;
  totalFleetValue: number;
  monthlyOperationalCosts: number;
}

interface Contract {
  id: string;
  title: string;
  type: 'diving' | 'pipeline' | 'rov' | 'survey' | 'logistics';
  description: string;
  reward: number;
  duration: number; // in hours
  riskLevel: 'low' | 'medium' | 'high';
  reputationGain: number;
  isActive: boolean;
  startTime?: number;
  progress: number;
}

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function OffshoreTycoon() {
  const router = useRouter();
  const [gameState, setGameState] = useState<GameState>({
    playerId: 'player_1',
    money: 50000, // Starting with $50k
    reputation: 10,
    totalContracts: 0,
    completedContracts: 0,
    totalFleetValue: 0,
    monthlyOperationalCosts: 0,
  });

  const [activeContracts, setActiveContracts] = useState<Contract[]>([]);
  const [availableContracts, setAvailableContracts] = useState<Contract[]>([]);
  const [loading, setLoading] = useState(false);

  // Sample contracts based on game specification
  const contractTemplates: Omit<Contract, 'id' | 'isActive' | 'progress'>[] = [
    {
      title: 'ROV Riser Inspection',
      type: 'rov',
      description: 'Inspect subsea riser for damage and corrosion',
      reward: 50000,
      duration: 2,
      riskLevel: 'low',
      reputationGain: 5,
    },
    {
      title: 'Diving System Maintenance',
      type: 'diving',
      description: 'Underwater maintenance of platform structures',
      reward: 35000,
      duration: 1.5,
      riskLevel: 'medium',
      reputationGain: 3,
    },
    {
      title: 'Spool Installation',
      type: 'pipeline',
      description: 'Install connecting spool with diving support',
      reward: 120000,
      duration: 4,
      riskLevel: 'medium',
      reputationGain: 8,
    },
    {
      title: 'Subsea Survey',
      type: 'survey',
      description: 'Geophysical mapping of seafloor',
      reward: 75000,
      duration: 3,
      riskLevel: 'low',
      reputationGain: 6,
    },
    {
      title: 'Personnel Transport',
      type: 'logistics',
      description: 'Crew change and supply delivery',
      reward: 25000,
      duration: 1,
      riskLevel: 'low',
      reputationGain: 2,
    },
  ];

  // Initialize available contracts
  useEffect(() => {
    generateAvailableContracts();
    loadGameState();
  }, []);

  // Update active contracts progress
  useEffect(() => {
    const interval = setInterval(() => {
      setActiveContracts(prev => 
        prev.map(contract => {
          if (contract.startTime) {
            const elapsed = (Date.now() - contract.startTime) / (1000 * 60 * 60); // hours
            const newProgress = Math.min((elapsed / contract.duration) * 100, 100);
            
            if (newProgress >= 100 && contract.progress < 100) {
              // Contract completed
              completeContract(contract);
            }
            
            return { ...contract, progress: newProgress };
          }
          return contract;
        })
      );
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const loadGameState = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state/${gameState.playerId}`);
      if (response.ok) {
        const data = await response.json();
        setGameState(data);
      }
    } catch (error) {
      console.error('Error loading game state:', error);
    }
  };

  const generateAvailableContracts = () => {
    const shuffled = [...contractTemplates].sort(() => 0.5 - Math.random());
    const selected = shuffled.slice(0, 3).map(template => ({
      ...template,
      id: Math.random().toString(36).substr(2, 9),
      isActive: false,
      progress: 0,
    }));
    setAvailableContracts(selected);
  };

  const acceptContract = async (contract: Contract) => {
    if (gameState.money < 10000) {
      Alert.alert('Insufficient Funds', 'You need at least $10,000 to start a contract for operational costs.');
      return;
    }

    setLoading(true);
    
    try {
      // Start the contract
      const activeContract = {
        ...contract,
        isActive: true,
        startTime: Date.now(),
      };

      setActiveContracts(prev => [...prev, activeContract]);
      setAvailableContracts(prev => prev.filter(c => c.id !== contract.id));
      
      // Deduct operational costs
      setGameState(prev => ({
        ...prev,
        money: prev.money - 10000,
        totalContracts: prev.totalContracts + 1,
      }));

      // Save game state to backend
      await saveGameState();
      
      Alert.alert('Contract Started', `${contract.title} is now in progress!`);
    } catch (error) {
      console.error('Error accepting contract:', error);
      Alert.alert('Error', 'Failed to start contract. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const completeContract = async (contract: Contract) => {
    setActiveContracts(prev => prev.filter(c => c.id !== contract.id));
    
    setGameState(prev => ({
      ...prev,
      money: prev.money + contract.reward,
      reputation: prev.reputation + contract.reputationGain,
      completedContracts: prev.completedContracts + 1,
    }));

    Alert.alert(
      'Contract Completed!', 
      `${contract.title} completed successfully!\n\nEarnings: $${contract.reward.toLocaleString()}\nReputation: +${contract.reputationGain}`
    );

    // Generate new contracts when one is completed
    if (availableContracts.length < 3) {
      generateAvailableContracts();
    }

    await saveGameState();
  };

  const speedUpContract = (contractId: string) => {
    if (gameState.money < 25000) {
      Alert.alert('Insufficient Funds', 'Speed up costs $25,000');
      return;
    }

    setActiveContracts(prev => 
      prev.map(contract => 
        contract.id === contractId 
          ? { ...contract, progress: Math.min(contract.progress + 50, 100) }
          : contract
      )
    );

    setGameState(prev => ({
      ...prev,
      money: prev.money - 25000,
    }));

    Alert.alert('Contract Accelerated', 'Progress boosted by 50%!');
  };

  const saveGameState = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(gameState),
      });
      
      if (!response.ok) {
        throw new Error('Failed to save game state');
      }
    } catch (error) {
      console.error('Error saving game state:', error);
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'diving': return 'water';
      case 'pipeline': return 'git-network';
      case 'rov': return 'hardware-chip';
      case 'survey': return 'map';
      case 'logistics': return 'boat';
      default: return 'business';
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'low': return '#4CAF50';
      case 'medium': return '#FF9800';
      case 'high': return '#F44336';
      default: return '#757575';
    }
  };

  const formatMoney = (amount: number) => {
    return `$${amount.toLocaleString()}`;
  };

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="light" />
      
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerContent}>
          <Text style={styles.gameTitle}>Offshore Tycoon</Text>
          <Text style={styles.subtitle}>Build Your Maritime Empire</Text>
        </View>
      </View>

      {/* Navigation Tabs */}
      <View style={styles.navigationContainer}>
        <TouchableOpacity style={styles.navTab} onPress={() => {}}>
          <Ionicons name="business" size={20} color="#4CAF50" />
          <Text style={[styles.navTabText, { color: '#4CAF50' }]}>Operations</Text>
        </TouchableOpacity>
        
        <TouchableOpacity style={styles.navTab} onPress={() => router.push('/fleet')}>
          <Ionicons name="boat" size={20} color="#A0A6B1" />
          <Text style={styles.navTabText}>Fleet</Text>
        </TouchableOpacity>
        
        <TouchableOpacity style={styles.navTab} onPress={() => router.push('/crew')}>
          <Ionicons name="people" size={20} color="#A0A6B1" />
          <Text style={styles.navTabText}>Crew</Text>
        </TouchableOpacity>
      </View>

      {/* Stats Dashboard */}
      <View style={styles.statsContainer}>
        <View style={styles.statCard}>
          <Ionicons name="cash" size={24} color="#4CAF50" />
          <Text style={styles.statValue}>{formatMoney(gameState.money)}</Text>
          <Text style={styles.statLabel}>Capital</Text>
        </View>
        
        <View style={styles.statCard}>
          <Ionicons name="star" size={24} color="#FFD700" />
          <Text style={styles.statValue}>{gameState.reputation}</Text>
          <Text style={styles.statLabel}>Reputation</Text>
        </View>
        
        <View style={styles.statCard}>
          <Ionicons name="checkmark-circle" size={24} color="#2196F3" />
          <Text style={styles.statValue}>{gameState.completedContracts}</Text>
          <Text style={styles.statLabel}>Completed</Text>
        </View>
      </View>

      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {/* Active Contracts */}
        {activeContracts.length > 0 && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Active Operations</Text>
            {activeContracts.map(contract => (
              <View key={contract.id} style={styles.contractCard}>
                <View style={styles.contractHeader}>
                  <View style={styles.contractInfo}>
                    <Ionicons 
                      name={getTypeIcon(contract.type)} 
                      size={20} 
                      color="#4CAF50" 
                    />
                    <Text style={styles.contractTitle}>{contract.title}</Text>
                  </View>
                  <Text style={styles.contractReward}>{formatMoney(contract.reward)}</Text>
                </View>
                
                <Text style={styles.contractDescription}>{contract.description}</Text>
                
                <View style={styles.progressContainer}>
                  <View style={styles.progressBar}>
                    <View 
                      style={[
                        styles.progressFill, 
                        { width: `${contract.progress}%` }
                      ]} 
                    />
                  </View>
                  <Text style={styles.progressText}>{Math.round(contract.progress)}%</Text>
                </View>
                
                {contract.progress < 100 && (
                  <TouchableOpacity 
                    style={styles.speedUpButton}
                    onPress={() => speedUpContract(contract.id)}
                  >
                    <Ionicons name="flash" size={16} color="#FFF" />
                    <Text style={styles.speedUpText}>Speed Up ($25k)</Text>
                  </TouchableOpacity>
                )}
              </View>
            ))}
          </View>
        )}

        {/* Available Contracts */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>Available Contracts</Text>
            <TouchableOpacity onPress={generateAvailableContracts}>
              <Ionicons name="refresh" size={24} color="#4CAF50" />
            </TouchableOpacity>
          </View>
          
          {availableContracts.map(contract => (
            <View key={contract.id} style={styles.contractCard}>
              <View style={styles.contractHeader}>
                <View style={styles.contractInfo}>
                  <Ionicons 
                    name={getTypeIcon(contract.type)} 
                    size={20} 
                    color="#4CAF50" 
                  />
                  <Text style={styles.contractTitle}>{contract.title}</Text>
                </View>
                <Text style={styles.contractReward}>{formatMoney(contract.reward)}</Text>
              </View>
              
              <Text style={styles.contractDescription}>{contract.description}</Text>
              
              <View style={styles.contractDetails}>
                <View style={styles.detailItem}>
                  <Ionicons name="time" size={14} color="#757575" />
                  <Text style={styles.detailText}>{contract.duration}h</Text>
                </View>
                <View style={styles.detailItem}>
                  <Ionicons name="warning" size={14} color={getRiskColor(contract.riskLevel)} />
                  <Text style={[styles.detailText, { color: getRiskColor(contract.riskLevel) }]}>
                    {contract.riskLevel.toUpperCase()}
                  </Text>
                </View>
                <View style={styles.detailItem}>
                  <Ionicons name="star" size={14} color="#FFD700" />
                  <Text style={styles.detailText}>+{contract.reputationGain}</Text>
                </View>
              </View>
              
              <TouchableOpacity 
                style={styles.acceptButton}
                onPress={() => acceptContract(contract)}
                disabled={loading}
              >
                <Text style={styles.acceptButtonText}>
                  {loading ? 'Starting...' : 'Accept Contract'}
                </Text>
              </TouchableOpacity>
            </View>
          ))}
        </View>

        {/* Quick Access Panel */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Management</Text>
          
          <View style={styles.quickAccessContainer}>
            <TouchableOpacity 
              style={styles.quickAccessCard}
              onPress={() => router.push('/fleet')}
            >
              <Ionicons name="boat" size={32} color="#2196F3" />
              <Text style={styles.quickAccessTitle}>Fleet Management</Text>
              <Text style={styles.quickAccessSubtitle}>Vessels & Equipment</Text>
              <Text style={styles.quickAccessValue}>${gameState.totalFleetValue.toLocaleString()}</Text>
            </TouchableOpacity>
            
            <TouchableOpacity 
              style={styles.quickAccessCard}
              onPress={() => router.push('/crew')}
            >
              <Ionicons name="people" size={32} color="#FF9800" />
              <Text style={styles.quickAccessTitle}>Crew Management</Text>
              <Text style={styles.quickAccessSubtitle}>Offshore Personnel</Text>
              <Text style={styles.quickAccessValue}>${gameState.monthlyOperationalCosts.toLocaleString()}/mo</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0A0E1A',
  },
  header: {
    backgroundColor: '#1A2332',
    paddingHorizontal: 20,
    paddingVertical: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#2A3441',
  },
  headerContent: {
    alignItems: 'center',
  },
  gameTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: '#A0A6B1',
  },
  navigationContainer: {
    flexDirection: 'row',
    backgroundColor: '#1A2332',
    paddingHorizontal: 20,
    paddingBottom: 10,
    borderBottomWidth: 1,
    borderBottomColor: '#2A3441',
  },
  navTab: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
  },
  navTabText: {
    marginLeft: 6,
    fontSize: 14,
    color: '#A0A6B1',
    fontWeight: '600',
  },
  statsContainer: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    paddingVertical: 16,
    justifyContent: 'space-between',
  },
  statCard: {
    flex: 1,
    backgroundColor: '#1A2332',
    padding: 16,
    marginHorizontal: 4,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  statValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 8,
  },
  statLabel: {
    fontSize: 12,
    color: '#A0A6B1',
    marginTop: 4,
  },
  scrollView: {
    flex: 1,
  },
  section: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  contractCard: {
    backgroundColor: '#1A2332',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  contractHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  contractInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  contractTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginLeft: 8,
    flex: 1,
  },
  contractReward: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  contractDescription: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 12,
    lineHeight: 20,
  },
  contractDetails: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 16,
  },
  detailItem: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  detailText: {
    fontSize: 12,
    color: '#A0A6B1',
    marginLeft: 4,
  },
  acceptButton: {
    backgroundColor: '#4CAF50',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  acceptButtonText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  progressContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
  },
  progressBar: {
    flex: 1,
    height: 8,
    backgroundColor: '#2A3441',
    borderRadius: 4,
    marginRight: 12,
  },
  progressFill: {
    height: '100%',
    backgroundColor: '#4CAF50',
    borderRadius: 4,
  },
  progressText: {
    fontSize: 12,
    color: '#A0A6B1',
    minWidth: 35,
  },
  speedUpButton: {
    backgroundColor: '#FF9800',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
    borderRadius: 6,
  },
  speedUpText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 4,
  },
  quickAccessContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  quickAccessCard: {
    flex: 1,
    backgroundColor: '#1A2332',
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  quickAccessTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 12,
    textAlign: 'center',
  },
  quickAccessSubtitle: {
    fontSize: 12,
    color: '#A0A6B1',
    marginTop: 4,
    textAlign: 'center',
  },
  quickAccessValue: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#4CAF50',
    marginTop: 8,
  },
});