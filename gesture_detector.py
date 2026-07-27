"""
HoloWeave Phase 2
Two-hand frame gesture detector
"""


import math


class GestureDetector:


    def __init__(self):

        # activation delay
        self.activation_frames = 0

        # required stable frames
        self.required_frames = 10



    def distance(self, p1, p2):

        return math.sqrt(
            (p1[0]-p2[0])**2 +
            (p1[1]-p2[1])**2
        )



    def index_open(self, hand):

        points = hand.pixels

        index_tip = points[8]
        index_base = points[5]


        distance = self.distance(
            index_tip,
            index_base
        )


        return distance > 45



    def thumb_open(self, hand):

        points = hand.pixels


        thumb_tip = points[4]
        thumb_base = points[2]


        distance = self.distance(
            thumb_tip,
            thumb_base
        )


        return distance > 35



    def hand_ready(self, hand):

        return (
            self.index_open(hand)
            and
            self.thumb_open(hand)
        )



    def detect(self, hands):


        if len(hands) != 2:

            self.activation_frames = 0
            return False



        left_hand = hands[0]
        right_hand = hands[1]


        left_ready = self.hand_ready(
            left_hand
        )

        right_ready = self.hand_ready(
            right_hand
        )


        gesture = (
            left_ready
            and
            right_ready
        )



        if gesture:

            self.activation_frames += 1

        else:

            self.activation_frames = 0



        return (
            self.activation_frames
            >=
            self.required_frames
        )