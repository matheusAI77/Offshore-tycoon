import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Modal,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';

// Types
interface CrewMember {
  id: string;
  name: string;
  position: string;
  skillLevel: number;
  monthlySalary: number;
  efficiency: number;
  experience: number;
  hired: boolean;
  hireDate: string;
  lastTraining?: string;
}

interface CrewPosition {
  position: string;
  title: string;
  description: string;
  baseSalary: number;
  skillRange: number[];
  requirements: string;
}

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function CrewManagement() {
  const [crew, setCrew] = useState<CrewMember[]>([]);
  const [crewMarket, setCrewMarket] = useState<CrewPosition[]>([]);
  const [modalVisible, setModalVisible] = useState(false);
  const [selectedPosition, setSelectedPosition] = useState<CrewPosition | null>(null);
  const [availableCandidates, setAvailableCandidates] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [playerMoney, setPlayerMoney] = useState(50000);

  const playerId = 'player_1';

  useEffect(() => {
    loadCrewData();
    loadCrewMarket();
    loadPlayerMoney();
  }, []);

  const loadCrewData = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/crew/${playerId}`);
      if (response.ok) {
        const crewData = await response.json();
        setCrew(crewData);
      }
    } catch (error) {
      console.error('Error loading crew data:', error);
    }
  };

  const loadCrewMarket = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/market/crew`);
      if (response.ok) {
        const marketData = await response.json();
        setCrewMarket(marketData);
      }
    } catch (error) {
      console.error('Error loading crew market:', error);
    }
  };

  const loadPlayerMoney = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state/${playerId}`);
      if (response.ok) {
        const gameState = await response.json();
        setPlayerMoney(gameState.money);
      }
    } catch (error) {
      console.error('Error loading player money:', error);
    }
  };

  const generateCandidates = (position: CrewPosition) => {
    const candidates = [];
    const firstNames = [
      'Alex', 'Morgan', 'Casey', 'Jordan', 'Taylor', 'Jamie', 'Riley', 'Blake',
      'Cameron', 'Avery', 'Quinn', 'Sage', 'River', 'Phoenix', 'Rowan'
    ];
    const lastNames = [
      'Anderson', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller',
      'Davis', 'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez'
    ];

    for (let i = 0; i < 3; i++) {
      const firstName = firstNames[Math.floor(Math.random() * firstNames.length)];
      const lastName = lastNames[Math.floor(Math.random() * lastNames.length)];
      const skillLevel = Math.floor(Math.random() * (position.skillRange[1] - position.skillRange[0])) + position.skillRange[0];
      const salaryMultiplier = 0.8 + (skillLevel / 100) * 0.6; // 80% to 140% of base salary based on skill
      
      candidates.push({
        name: `${firstName} ${lastName}`,
        position: position.position,
        skillLevel: skillLevel,
        monthlySalary: Math.round(position.baseSalary * salaryMultiplier),
        experience: Math.floor(Math.random() * 120) + 6, // 6-126 months experience
      });
    }

    return candidates;
  };

  const openHiringModal = (position: CrewPosition) => {
    setSelectedPosition(position);
    setAvailableCandidates(generateCandidates(position));
    setModalVisible(true);
  };

  const hireCrewMember = async (candidate: any) => {
    if (playerMoney < candidate.monthlySalary) {
      Alert.alert('Insufficient Funds', `You need $${candidate.monthlySalary.toLocaleString()} for the first month's salary.`);
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/crew`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          playerId,
          name: candidate.name,
          position: candidate.position,
          monthlySalary: candidate.monthlySalary,
          skillLevel: candidate.skillLevel,
        }),
      });

      if (response.ok) {
        // Deduct first month's salary
        const newMoney = playerMoney - candidate.monthlySalary;
        await updatePlayerMoney(newMoney);
        setPlayerMoney(newMoney);

        Alert.alert('Success!', `${candidate.name} has been hired successfully!`);
        await loadCrewData();
        setModalVisible(false);
      } else {
        throw new Error('Failed to hire crew member');
      }
    } catch (error) {
      console.error('Error hiring crew member:', error);
      Alert.alert('Error', 'Failed to hire crew member. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const trainCrewMember = async (crewMember: CrewMember) => {
    const trainingCost = Math.round(crewMember.monthlySalary * 0.5); // 50% of monthly salary
    
    if (playerMoney < trainingCost) {
      Alert.alert('Insufficient Funds', `Training costs $${trainingCost.toLocaleString()}.`);
      return;
    }

    Alert.alert(
      'Confirm Training',
      `Train ${crewMember.name} for $${trainingCost.toLocaleString()}?\n\nThis will improve their skills and efficiency.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Train',
          onPress: async () => {
            try {
              const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/crew/${crewMember.id}/train`, {
                method: 'PUT',
                headers: {
                  'Content-Type': 'application/json',
                },
                body: JSON.stringify({ training_cost: trainingCost }),
              });

              if (response.ok) {
                const result = await response.json();
                const newMoney = playerMoney - trainingCost;
                await updatePlayerMoney(newMoney);
                setPlayerMoney(newMoney);

                Alert.alert('Training Complete!', result.message);
                await loadCrewData();
              } else {
                throw new Error('Failed to train crew member');
              }
            } catch (error) {
              console.error('Error training crew member:', error);
              Alert.alert('Error', 'Failed to complete training. Please try again.');
            }
          }
        }
      ]
    );
  };

  const fireCrewMember = async (crewMember: CrewMember) => {
    Alert.alert(
      'Confirm Dismissal',
      `Are you sure you want to dismiss ${crewMember.name}?\n\nThis action cannot be undone.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Dismiss',
          style: 'destructive',
          onPress: async () => {
            try {
              const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/crew/${crewMember.id}`, {
                method: 'DELETE',
              });

              if (response.ok) {
                Alert.alert('Success', `${crewMember.name} has been dismissed.`);
                await loadCrewData();
              } else {
                throw new Error('Failed to dismiss crew member');
              }
            } catch (error) {
              console.error('Error dismissing crew member:', error);
              Alert.alert('Error', 'Failed to dismiss crew member. Please try again.');
            }
          }
        }
      ]
    );
  };

  const updatePlayerMoney = async (newMoney: number) => {
    try {
      await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          playerId,
          money: newMoney,
          reputation: 10,
          totalContracts: 0,
          completedContracts: 0,
        }),
      });
    } catch (error) {
      console.error('Error updating player money:', error);
    }
  };

  const getPositionIcon = (position: string) => {
    switch (position) {
      case 'marine_crew': return 'boat';
      case 'galley': return 'restaurant';
      case 'steward': return 'bed';
      case 'rov_pilot': return 'hardware-chip';
      case 'supervisor': return 'people';
      case 'offshore_manager': return 'briefcase';
      case 'safety_tech': return 'shield-checkmark';
      case 'engine_crew': return 'cog';
      case 'deck_crew': return 'construct';
      default: return 'person';
    }
  };

  const getSkillColor = (skillLevel: number) => {
    if (skillLevel >= 80) return '#4CAF50';
    if (skillLevel >= 60) return '#FF9800';
    if (skillLevel >= 40) return '#2196F3';
    return '#F44336';
  };

  const formatMoney = (amount: number) => {
    return `$${amount.toLocaleString()}`;
  };

  const renderCrewMember = (member: CrewMember) => (
    <View key={member.id} style={styles.crewCard}>
      <View style={styles.crewHeader}>
        <View style={styles.crewInfo}>
          <Ionicons 
            name={getPositionIcon(member.position)} 
            size={24} 
            color="#4CAF50" 
          />
          <View style={styles.crewDetails}>
            <Text style={styles.crewName}>{member.name}</Text>
            <Text style={styles.crewPosition}>
              {crewMarket.find(p => p.position === member.position)?.title || member.position}
            </Text>
          </View>
        </View>
        <View style={styles.salaryContainer}>
          <Text style={styles.salaryAmount}>{formatMoney(member.monthlySalary)}</Text>
          <Text style={styles.salaryLabel}>monthly</Text>
        </View>
      </View>

      <View style={styles.crewStats}>
        <View style={styles.statItem}>
          <Text style={styles.statLabel}>Skill Level</Text>
          <View style={styles.skillBar}>
            <View 
              style={[
                styles.skillFill, 
                { 
                  width: `${member.skillLevel}%`,
                  backgroundColor: getSkillColor(member.skillLevel)
                }
              ]} 
            />
          </View>
          <Text style={[styles.skillText, { color: getSkillColor(member.skillLevel) }]}>
            {member.skillLevel}%
          </Text>
        </View>

        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Experience:</Text>
          <Text style={styles.statValue}>{member.experience} months</Text>
        </View>

        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Efficiency:</Text>
          <Text style={styles.statValue}>{Math.round(member.efficiency * 100)}%</Text>
        </View>
      </View>

      <View style={styles.crewActions}>
        <TouchableOpacity 
          style={styles.trainButton}
          onPress={() => trainCrewMember(member)}
        >
          <Ionicons name="school" size={16} color="#FFF" />
          <Text style={styles.actionButtonText}>Train</Text>
        </TouchableOpacity>

        <TouchableOpacity 
          style={styles.fireButton}
          onPress={() => fireCrewMember(member)}
        >
          <Ionicons name="person-remove" size={16} color="#FFF" />
          <Text style={styles.actionButtonText}>Dismiss</Text>
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderPosition = (position: CrewPosition) => {
    const currentStaff = crew.filter(c => c.position === position.position).length;
    
    return (
      <View key={position.position} style={styles.positionCard}>
        <View style={styles.positionHeader}>
          <View style={styles.positionInfo}>
            <Ionicons 
              name={getPositionIcon(position.position)} 
              size={24} 
              color="#2196F3" 
            />
            <View style={styles.positionDetails}>
              <Text style={styles.positionTitle}>{position.title}</Text>
              <Text style={styles.positionCount}>
                {currentStaff} staff member{currentStaff !== 1 ? 's' : ''}
              </Text>
            </View>
          </View>
          <Text style={styles.baseSalary}>{formatMoney(position.baseSalary)}</Text>
        </View>

        <Text style={styles.positionDescription}>{position.description}</Text>
        <Text style={styles.positionRequirements}>{position.requirements}</Text>

        <TouchableOpacity 
          style={styles.hireButton}
          onPress={() => openHiringModal(position)}
        >
          <Ionicons name="person-add" size={16} color="#FFF" />
          <Text style={styles.hireButtonText}>View Candidates</Text>
        </TouchableOpacity>
      </View>
    );
  };

  const renderCandidate = (candidate: any, index: number) => (
    <View key={index} style={styles.candidateCard}>
      <View style={styles.candidateHeader}>
        <Text style={styles.candidateName}>{candidate.name}</Text>
        <Text style={styles.candidateSalary}>{formatMoney(candidate.monthlySalary)}/month</Text>
      </View>

      <View style={styles.candidateStats}>
        <View style={styles.candidateStat}>
          <Text style={styles.candidateStatLabel}>Skill Level:</Text>
          <Text style={[styles.candidateStatValue, { color: getSkillColor(candidate.skillLevel) }]}>
            {candidate.skillLevel}%
          </Text>
        </View>
        <View style={styles.candidateStat}>
          <Text style={styles.candidateStatLabel}>Experience:</Text>
          <Text style={styles.candidateStatValue}>{candidate.experience} months</Text>
        </View>
      </View>

      <TouchableOpacity 
        style={styles.hireButton}
        onPress={() => hireCrewMember(candidate)}
        disabled={loading}
      >
        <Text style={styles.hireButtonText}>
          {loading ? 'Hiring...' : 'Hire'}
        </Text>
      </TouchableOpacity>
    </View>
  );

  const getTotalMonthlyCosts = () => {
    return crew.reduce((total, member) => total + member.monthlySalary, 0);
  };

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Crew Management</Text>
        <View style={styles.moneyIndicator}>
          <Ionicons name="cash" size={20} color="#4CAF50" />
          <Text style={styles.moneyText}>{formatMoney(playerMoney)}</Text>
        </View>
      </View>

      {/* Monthly Costs Summary */}
      <View style={styles.costsContainer}>
        <View style={styles.costStat}>
          <Text style={styles.costLabel}>Monthly Payroll</Text>
          <Text style={styles.costValue}>{formatMoney(getTotalMonthlyCosts())}</Text>
        </View>
        <View style={styles.costStat}>
          <Text style={styles.costLabel}>Crew Size</Text>
          <Text style={styles.costValue}>{crew.length}</Text>
        </View>
      </View>

      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {/* Current Crew */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Your Crew</Text>
          
          {crew.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="people-outline" size={48} color="#A0A6B1" />
              <Text style={styles.emptyStateText}>No crew hired yet</Text>
              <Text style={styles.emptyStateSubtext}>Hire your first team members below</Text>
            </View>
          ) : (
            crew.map(renderCrewMember)
          )}
        </View>

        {/* Available Positions */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Available Positions</Text>
          {crewMarket.map(renderPosition)}
        </View>
      </ScrollView>

      {/* Hiring Modal */}
      <Modal
        animationType="slide"
        transparent={true}
        visible={modalVisible}
        onRequestClose={() => setModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            {selectedPosition && (
              <>
                <View style={styles.modalHeader}>
                  <Text style={styles.modalTitle}>Hire {selectedPosition.title}</Text>
                  <TouchableOpacity onPress={() => setModalVisible(false)}>
                    <Ionicons name="close" size={24} color="#A0A6B1" />
                  </TouchableOpacity>
                </View>
                
                <Text style={styles.modalDescription}>{selectedPosition.description}</Text>
                
                <Text style={styles.candidatesTitle}>Available Candidates:</Text>
                {availableCandidates.map(renderCandidate)}
              </>
            )}
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0A0E1A',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#1A2332',
    borderBottomWidth: 1,
    borderBottomColor: '#2A3441',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  moneyIndicator: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#2A3441',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  moneyText: {
    color: '#4CAF50',
    fontWeight: 'bold',
    marginLeft: 4,
  },
  costsContainer: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#1A2332',
  },
  costStat: {
    flex: 1,
    alignItems: 'center',
  },
  costLabel: {
    fontSize: 12,
    color: '#A0A6B1',
    marginBottom: 4,
  },
  costValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  scrollView: {
    flex: 1,
  },
  section: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 16,
    marginTop: 16,
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 40,
  },
  emptyStateText: {
    fontSize: 18,
    color: '#A0A6B1',
    marginTop: 16,
  },
  emptyStateSubtext: {
    fontSize: 14,
    color: '#757575',
    marginTop: 8,
  },
  crewCard: {
    backgroundColor: '#1A2332',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  crewHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  crewInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  crewDetails: {
    marginLeft: 12,
    flex: 1,
  },
  crewName: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  crewPosition: {
    fontSize: 14,
    color: '#A0A6B1',
    marginTop: 2,
  },
  salaryContainer: {
    alignItems: 'flex-end',
  },
  salaryAmount: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  salaryLabel: {
    fontSize: 12,
    color: '#A0A6B1',
  },
  crewStats: {
    marginBottom: 16,
  },
  statItem: {
    marginBottom: 12,
  },
  statLabel: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 4,
  },
  skillBar: {
    height: 8,
    backgroundColor: '#2A3441',
    borderRadius: 4,
    marginBottom: 4,
  },
  skillFill: {
    height: '100%',
    borderRadius: 4,
  },
  skillText: {
    fontSize: 12,
    fontWeight: 'bold',
    textAlign: 'right',
  },
  statRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  statValue: {
    fontSize: 14,
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  crewActions: {
    flexDirection: 'row',
    gap: 12,
  },
  trainButton: {
    flex: 1,
    backgroundColor: '#2196F3',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    borderRadius: 8,
  },
  fireButton: {
    flex: 1,
    backgroundColor: '#F44336',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    borderRadius: 8,
  },
  actionButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 4,
  },
  positionCard: {
    backgroundColor: '#1A2332',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  positionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  positionInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  positionDetails: {
    marginLeft: 12,
    flex: 1,
  },
  positionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  positionCount: {
    fontSize: 12,
    color: '#A0A6B1',
    marginTop: 2,
  },
  baseSalary: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#2196F3',
  },
  positionDescription: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 8,
    lineHeight: 20,
  },
  positionRequirements: {
    fontSize: 12,
    color: '#757575',
    marginBottom: 16,
    fontStyle: 'italic',
  },
  hireButton: {
    backgroundColor: '#4CAF50',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
    borderRadius: 8,
  },
  hireButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 4,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    justifyContent: 'center',
  },
  modalContent: {
    backgroundColor: '#1A2332',
    margin: 20,
    borderRadius: 16,
    padding: 20,
    maxHeight: '80%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    flex: 1,
  },
  modalDescription: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 20,
    lineHeight: 20,
  },
  candidatesTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 12,
  },
  candidateCard: {
    backgroundColor: '#2A3441',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  candidateHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  candidateName: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  candidateSalary: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  candidateStats: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  candidateStat: {
    flex: 1,
  },
  candidateStatLabel: {
    fontSize: 12,
    color: '#A0A6B1',
  },
  candidateStatValue: {
    fontSize: 14,
    fontWeight: 'bold',
    marginTop: 2,
  },
});