# -*- coding: utf-8 -*-
"""
ThermoTek T257P Chiller control script, created in Python 3.8.2.

Created by MB
"""

import serial
import platform
import json
import sys

#maxResponseLen = 22
#CR = '\r'


def linuxDriver(port):
    counter = 0
    b = False
    while b == False:
        try:
            chiller = serial.Serial('/dev/ttyUSB' + str(port), baudrate=9600, bytesize=8,
                                    parity='N', xonxoff=True, stopbits=serial.STOPBITS_ONE, timeout=1)
            b = True
        except:
            counter += 1
            if counter > 10:
                b = True
                print('Could not open the communication port. Please check if the port number in your source code matches the USB number in your OS.')
                sys.exit('Communication Error.')
    return chiller


def winDriver(port):
    counter = 0
    b = False
    while b == False:
        try:
            chiller = serial.Serial('COM' + str(port), baudrate=9600, bytesize=8,
                                    parity='N', xonxoff=True, stopbits=serial.STOPBITS_ONE, timeout=1)
            b = True
        except:
            counter += 1
            if counter > 10:
                b = True
                print('Could not open the communication port. Please check if the port number in your source code matches the USB number in your OS.')
                sys.exit('Communication Error.')
    return chiller


def checkSum(comand):
    return (hex(sum(bytes(comand, 'ascii')))[-2:])  # check sum


class Chiller:
    def __init__(self, port):
        self.port = int(port)
        OS = platform.system()
        if OS == 'Linux':
            print('OS = Linux')
            self.chiller = linuxDriver(self.port)
        elif OS == 'Windows':
            print('OS = Windows')
            self.chiller = winDriver(self.port)
        else:
            print('unknown OS')
        self.warnings1 = json.load(open('json/Warning1.json'))
        self.alarm1 = json.load(open('json/Alarm1.json'))
        self.alarm2_1 = json.load(open('json/Alarm2_1.json'))
        self.alarm2_2 = json.load(open('json/Alarm2_2.json'))
        self.statusModes = {'0': 'AutoStart',
                            '1': 'Standby',
                            '2': 'Run',
                            '3': 'Safety',
                            '4': 'Test'}

    def __del__(self):
        self.chiller.close()

    def write(self, comand):
        comand = comand + checkSum(comand) + '\r'  # check sum
        self.chiller.flush()
        self.chiller.write(comand.encode())
        self.chiller.flush()
        #outMessage = self.chiller.read(22).decode("utf-8").strip()
        outMessage = self.chiller.readline().decode("utf-8").strip()
        #print (outMessage)
        chSum = outMessage[-2:].lower()
        if chSum == checkSum(outMessage[:-2]).lower():
            #print('read OK')
            pass
        else:
            print('Checksum ERR: ', chSum, '!=',
                  checkSum(outMessage[:-2]).lower())
            print(chSum)
            print(checkSum(outMessage[:-2]))
        return (outMessage)

    def readTemp(self):
        comand = '.0104rSupplyT'
        outMessage = self.write(comand)
        #outMessage = chiller.read_until(terminator=CR, size=maxResponseLen).decode("utf-8").strip()
        print(outMessage)
        #messageLen = len(outMessage)-2
        #temp = float(outMessage[messageLen-5:messageLen])/10.
        temp = float(outMessage[14:-2])/10.
        return (temp)

    def readFlow(self):
        comand = '.0109rProsFlo'
        outMessage = self.write(comand)
        print(outMessage)
        #messageLen = len(outMessage)-2
        flow = float(outMessage[14:-2])/10.
        return (flow)

    def readAlarm(self, onlyRelevant=True):
        comand = '.0118rAlrmLv1'
        outMessage1 = self.write(comand)[14:-2]
        #print (outMessage1)
        for i, key in enumerate(['A0', 'A1', 'A2', 'A3', 'A4', 'A5']):
            if onlyRelevant == True and outMessage1[i] == '0':
                pass
            else:
                print(key, self.alarm1[key][outMessage1[i]])

        comand = '.0119rAlrmLv21'
        outMessage2_1 = self.write(comand)[15:-2]
        #print (outMessage2_1)
        for i, key in enumerate(['B0', 'B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7']):
            if onlyRelevant == True and outMessage2_1[i] == '0':
                pass
            else:
                print(key, self.alarm2_1[key][outMessage2_1[i]])

        comand = '.0119rAlrmLv22'
        outMessage2_2 = self.write(comand)[15:-2]
        #print (outMessage2_2)
        for i, key in enumerate(['C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7']):
            if onlyRelevant == True and outMessage2_2[i] == '0':
                pass
            else:
                print(key, self.alarm2_2[key][outMessage2_2[i]])

        return ([outMessage1, outMessage2_1, outMessage2_2])

    def readWarning(self, onlyRelevant=True):
        comand = '.0120rWarnLv1'
        outMessage = self.write(comand)[14:-2]
        warList = ['W0', 'W1', 'W2', 'W3']
        for i, key in enumerate(warList):
            if onlyRelevant == True and outMessage[i] == '0':
                pass
            else:
                print(key, self.warnings1[key][outMessage[i]])
        print(outMessage)
        return (outMessage)

    def status(self):
        comand = '.0101WatchDog'
        outMessage = self.write(comand)
        print (outMessage)
        print('ERR = ' + outMessage[5])
        print('ControlStatusMode = ' +
              outMessage[14] + ' - ' + self.statusModes[outMessage[14]])
        print('PumpON = ' + outMessage[15])
        print('Alarms = ' + outMessage[16])
        print('Warnings = ' + outMessage[17])
        return (outMessage[5]+outMessage[14:-2])
